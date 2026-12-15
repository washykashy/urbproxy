import time

from requests import RequestException

from .config import api, app, plain, secure, session, stats

sess = session()


def post(url, body, bearer=None):
    h = {'authorization': f'Bearer {bearer}'} if bearer else None
    r = sess.post(url, json=body, timeout=15, headers=h)
    r.raise_for_status()
    return r.json()


def register():
    return post(f'{api}registrations/clientApps/{app}/users/anonymous', {'clientApp': {'name': app}})['value']


def sectoken(account):
    return post(f'{api}security/tokens/accs', {'clientApp': {'name': app}, 'type': 'accs'}, account)['value']


def proxytoken(sec, sig):
    d = post(f'{api}security/tokens/accs-proxy', {'type': 'accs-proxy', 'clientApp': {'name': app}, 'signature': sig}, sec)
    exp = float(d.get('expirationTime') or 0)
    return d['value'], exp / 1000 if exp > 1e11 else exp


def entrypoint(t, code, sig):
    if t.get('host') and t.get('port'):
        return {'host': t['host'], 'port': int(t['port']), 'sig': sig, 'country': code}


def servers(sec):
    h = {'authorization': f'Bearer {sec}', 'x-client-app': app, 'pragma': 'no-cache'}
    for i in range(3):
        try:
            r = sess.get(f'{stats}entrypoints/countries', timeout=20, headers=h)
            r.raise_for_status()
            out = []
            for c in r.json()['countries']['elements']:
                code = c['code']['iso2']
                for s in c.get('servers', {}).get('elements') or ():
                    if s.get('accessType') == 'INACCESSIBLE':
                        continue
                    a = s.get('address') or {}
                    sig = s.get('signature', '')
                    addrs = (a.get('primary') or {}, *(a.get('secondary') or ()))
                    for t in addrs:
                        e = entrypoint(t, code, sig)
                        if e:
                            out.append(e)
            return out
        except (RequestException, ValueError, KeyError):
            if i == 2:
                raise
            time.sleep(2 * (i + 1))


def realip(timeout):
    for u in (*secure, *plain):
        try:
            for t in sess.get(u, timeout=timeout).text.replace('"', ' ').replace(',', ' ').split():
                if t.count('.') == 3 and t[0].isdigit():
                    return t
        except RequestException:
            pass