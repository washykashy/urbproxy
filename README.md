# urbproxy

urban vpn gives out free proxies through its browser extension. this does the same thing without the extension.
not official!!! i didn't find this out either, @generelschwerz did, about five years ago. creds to him!!! (and a lot of deepseek for the micro-optimizations)

```
pip install urbproxy
```

## using it

```python
import requests
import urbproxy

pool = urbproxy.Pool()

for url in urls:
    px = pool.pick()
    if not px:
        break
    requests.get(url, proxies=px, timeout=10)
```

`pick()` hands back a dict. `None` if the pool is empty, so check it. 

want the raw url instead? `pool.next()`. 
the rest is as normal, `len(pool)`, `iter(pool)`, `url in pool`, or use it as a context manager.
the file sits at `~/.urbproxy/pool.txt`. you can move it to a different place with `urbproxy.Pool('/path/pool.txt')` or set `URBPROXY_POOL`.

## the catch

the token is minted per entry, then it expires. this is the part that gets annoying. if you leave the pool alone, it slowly fills up with DEAD, USELESS PROXIES... nothing breaks, but it just wastes time. run the harvester and it rewrites the file with fresh ones.

## harvesting

```
urbproxy once
urbproxy loop
urbproxy verify
```

`once` is one cycle. `loop` keeps going, rewriting every 15 minutes or so.

`verify` is self explanatory, it probes what's already in the file and prints latency per entry.

all three take flags, `--country DE,NL`, `--top 20`, that sort of thing. from python it's `pool.harvest()`, `pool.verify()`, `pool.watch()`.

harvesting reprobes what you already have before replacing it, so decent nodes stick around. some nodes get thrown out, its usually cause they aren't proxying anything.

## note!!!!

needs requests.
python 3.9 or newer.
urban vpn can change their api whenever they feel like it. if a run suddenly returns nothing, that's probably why. i will be maintaining this, though.

## license

mit
