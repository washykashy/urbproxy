import concurrent.futures as cf
import os
import random
import threading
import time
import urllib.parse
from functools import partial
from operator import itemgetter

from .api import realip, register, servers, sectoken
from .config import defaults, pool_path
from .lock import acquire
from .probe import log, probe
from .store import read, stamp, write

rank = itemgetter('score')
host = urllib.parse.urlsplit


def hostname(row):
    return host(row).hostname or row.split(':')[0]


class Pool:
    __slots__ = ('path', 'ttl', 'lock', 'rows', 'cursor', 'mark', 'seen', '_hosts')

    def __init__(self, path=None, ttl=1.0):
        self.path = path or pool_path()
        self.ttl = ttl
        self.lock = threading.Lock()
        self.rows = []
        self.cursor = 0
        self.mark = 0.0
        self.seen = 0.0
        self._hosts = frozenset()

    def __len__(self):
        return len(self.rows)

    def __iter__(self):
        return iter(tuple(self.rows))

    def __contains__(self, url):
        return url in self.rows

    def __enter__(self):
        self.load()
        return self

    def __exit__(self, *exc):
        return False

    def __repr__(self):
        return f'Pool({self.path!r}, {len(self.rows)} entries)'

    @property
    def lockfile(self):
        return f'{self.path}.lock'

    def stale(self, now):
        # throttle the stat so hot loops do not syscall per pick
        if now - self.seen < self.ttl:
            return False
        self.seen = now
        return stamp(self.path) != self.mark

    def load(self, force=False):
        with self.lock:
            fresh = stamp(self.path)
            if not force and fresh == self.mark:
                return len(self.rows)
            rows = read(self.path)
            self.mark = fresh
            self.seen = time.monotonic()
            if rows:
                random.shuffle(rows)
                self.rows = rows
                self._hosts = frozenset(map(hostname, rows))
                self.cursor = 0
            return len(self.rows)

    def next(self):
        if self.stale(time.monotonic()):
            self.load()
        with self.lock:
            if not self.rows:
                return None
            # wrap the cursor instead of modulo per pick
            if self.cursor >= len(self.rows):
                self.cursor = 0
            p = self.rows[self.cursor]
            self.cursor += 1
            return p

    def pick(self):
        p = self.next()
        return {'http': p, 'https': p} if p else None

    def hosts(self):
        if not self.rows:
            self.load()
        return set(self._hosts)

    def save(self, rows):
        write(self.path, rows)
        self.load(force=True)

    def harvest(self, **opts):
        cfg = {**defaults, **opts}
        timeout = cfg['timeout']
        mine = realip(timeout)
        sec = sectoken(register())
        fresh = servers(sec)
        if cfg['country']:
            want = frozenset(cfg['country'].upper().split(','))
            fresh = [s for s in fresh if s['country'] in want]
        random.shuffle(fresh)
        picked = fresh[:cfg['maxservers'] or None]
        # reprobe what is already in the pool so good entries survive
        have = {s['host'] for s in picked}
        byhost = {s['host']: s for s in fresh}
        picked.extend(byhost[h] for h in self.hosts() if h in byhost and h not in have)
        out = []
        workers = min(cfg['workers'], len(picked)) or 1
        minsuccess = cfg['minsuccess']
        maxlatency = cfg['maxlatency']
        job = partial(probe, sec=sec, timeout=timeout, mine=mine)
        total = len(picked)
        with cf.ThreadPoolExecutor(workers) as ex:
            for n, r in enumerate(ex.map(job, picked), 1):
                if r and r['success'] >= minsuccess and r['latency'] <= maxlatency:
                    out.append(r)
                if not n % 25:
                    log(f'probe {n}/{total} live {len(out)}')
        out.sort(key=rank, reverse=True)
        rows = [e['url'] for e in out[:cfg['top'] or None]]
        self.save(rows)
        log(f'pool {len(rows)}')
        return len(rows)

    def verify(self, timeout=6.0, top=100):
        hs = self.hosts()
        if not hs:
            print('empty pool')
            return 1
        sec = sectoken(register())
        mine = realip(timeout)
        byhost = {s['host']: s for s in servers(sec)}
        checked = list(hs)[:top or None]
        ok = 0
        for h in checked:
            s = byhost.get(h)
            r = probe(s, sec, timeout, mine) if s else None
            print(f"{h}\t{r['latency']:.0f}ms https={r['https']}" if r else f'{h}\tdead')
            ok += bool(r)
        print(f'{ok}/{len(checked)} alive')
        return 0 if ok else 1

    def watch(self, **opts):
        cfg = {**defaults, **opts}
        interval = cfg['interval']
        os.makedirs(os.path.dirname(self.path) or '.', exist_ok=True)
        with open(self.lockfile, 'a+') as fh:
            if not acquire(fh):
                return 0
            while True:
                t0 = time.monotonic()
                try:
                    self.harvest(**opts)
                except Exception as e:
                    log(f'{type(e).__name__} {e}')
                time.sleep(max(0, interval - (time.monotonic() - t0)))