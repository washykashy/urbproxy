import statistics
import time
import urllib.parse

from requests import RequestException

from .api import proxytoken, sess
from .config import plain, rounds, secure


def log(msg):
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def url_for(host, port, tok):
    return f"http://{urllib.parse.quote(tok, safe='')}:1@{host}:{port}"


def score(ok, med, spread, https):
    return ok * 100 - min(med / 25, 30) - min(spread / 10, 10) + 10 * https


def timed(target, px, timeout, mine):
    t0 = time.perf_counter()
    try:
        r = sess.get(target, proxies=px, timeout=timeout, allow_redirects=False)
    except RequestException:
        return None
    # reject nodes that echo our own exit ip
    if r.status_code == 200 and not (mine and mine in r.text):
        return (time.perf_counter() - t0) * 1000


def supports_https(px, timeout):
    for u in secure:
        try:
            if sess.get(u, proxies=px, timeout=timeout, allow_redirects=False).status_code == 200:
                return True
        except RequestException:
            pass
    return False


def probe(s, sec, timeout, mine):
    try:
        tok, _ = proxytoken(sec, s['sig'])
    except RequestException:
        return None
    url = url_for(s['host'], s['port'], tok)
    px = {'http': url, 'https': url}
    lat = [d for d in (timed(plain[i % 2], px, timeout, mine) for i in range(rounds)) if d]
    if not lat:
        return None
    https = supports_https(px, timeout)
    med = statistics.median(lat)
    spread = statistics.pstdev(lat) if len(lat) > 1 else 0.0
    ok = len(lat) / rounds
    return {'host': s['host'], 'port': s['port'], 'country': s['country'], 'sig': s['sig'], 'url': url,
            'latency': med, 'https': https, 'success': ok, 'score': score(ok, med, spread, https)}