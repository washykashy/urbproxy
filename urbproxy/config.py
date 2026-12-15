import os

import requests

app = 'URBAN_SHIELD_BROWSER_EXTENSION'
api = 'https://api-pro.urban-vpn.com/rest/v1/'
stats = 'https://stats.urban-vpn.com/api/rest/v2/'
ua = ('mozilla/5.0 (windows nt 10.0; win64; x64) applewebkit/537.36 '
      '(khtml, like gecko) chrome/131.0.0.0 safari/537.36')
plain = ('http://httpbin.org/ip', 'http://api.ipify.org?format=json')
secure = ('https://api.ipify.org?format=json', 'https://httpbin.org/ip')
rounds = 2

env = 'URBPROXY_POOL'
home = os.path.join(os.path.expanduser('~'), '.urbproxy')

defaults = {'workers': 40, 'timeout': 6.0, 'maxservers': 250, 'country': '',
            'minsuccess': 1.0, 'maxlatency': 2000.0, 'top': 100, 'interval': 900.0}


def pool_path():
    return os.path.abspath(os.environ.get(env) or os.path.join(home, 'pool.txt'))


def session():
    s = requests.Session()
    s.headers.update({'user-agent': ua, 'accept': 'application/json'})
    return s