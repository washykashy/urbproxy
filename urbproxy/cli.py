import argparse
import sys

from .config import defaults, pool_path
from .pool import Pool


def build(argv=None):
    p = argparse.ArgumentParser(prog='urbproxy')
    p.add_argument('mode', nargs='?', default='loop', choices=['loop', 'once', 'verify'])
    p.add_argument('--path', default=pool_path())
    p.add_argument('--workers', type=int, default=defaults['workers'])
    p.add_argument('--timeout', type=float, default=defaults['timeout'])
    p.add_argument('--maxservers', type=int, default=defaults['maxservers'])
    p.add_argument('--country', default=defaults['country'])
    p.add_argument('--minsuccess', type=float, default=defaults['minsuccess'])
    p.add_argument('--maxlatency', type=float, default=defaults['maxlatency'])
    p.add_argument('--top', type=int, default=defaults['top'])
    p.add_argument('--interval', type=float, default=defaults['interval'])
    return p, vars(p.parse_args(argv))


def run(cfg):
    pool = Pool(cfg['path'])
    opts = {k: cfg[k] for k in defaults}
    if cfg['mode'] == 'verify':
        return pool.verify(cfg['timeout'], cfg['top'])
    if cfg['mode'] == 'once':
        return 0 if pool.harvest(**opts) else 1
    return pool.watch(**opts)


def main(argv=None):
    _, cfg = build(argv)
    return run(cfg)


if __name__ == '__main__':
    sys.exit(main())