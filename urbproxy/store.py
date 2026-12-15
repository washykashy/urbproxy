import os


def read(path):
    try:
        with open(path) as f:
            return [line.strip() for line in f if line.strip()]
    except OSError:
        return []


def stamp(path):
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return 0


def write(path, rows):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    tmp = f'{path}.tmp'
    with open(tmp, 'w', newline='\n') as f:
        f.write('\n'.join(rows) + '\n' if rows else '')
    os.replace(tmp, path)