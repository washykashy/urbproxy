from .config import defaults, env, home, pool_path
from .pool import Pool
from .probe import probe

__all__ = ['Pool', 'probe', 'pool', 'next', 'pick', 'defaults', 'env', 'home', 'pool_path']
__version__ = '0.1.0'


def pool(path=None):
    return Pool(path)


def next(path=None):
    return Pool(path).next()


def pick(path=None):
    return Pool(path).pick()