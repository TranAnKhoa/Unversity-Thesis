"""Read/write route pools in the format of results/common (one JSON line per driver/bundle), and the public inputs."""
import gzip
import hashlib
import json
import os
from pathlib import Path

# results/common of the Q1 repo (public inputs, hica copy). Next to this folder on ws3; else the Q1 repo (env Q1_REPO).
_here = Path(__file__).resolve().parent
COMMON = _here.parent / 'common'
if not COMMON.exists():
    COMMON = Path(os.environ.get('Q1_REPO', r'K:\Data Science\Q1 Research')) / 'results' / 'common'


def sha256_file(path):
    h = hashlib.sha256()
    with open(str(path), 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def load_pool(path, expected_sha256=None):
    if expected_sha256 and sha256_file(path) != expected_sha256:
        raise RuntimeError('pool hash mismatch: %s' % path)
    out = {}
    with gzip.open(str(path), 'rt', encoding='utf8') as f:
        for line in f:
            i, b, opts = json.loads(line)
            out.setdefault(i, {})
            if b is not None:
                out[i][frozenset(b)] = [(float(K), float(W)) for K, W in opts]
    return out


def save_pool(pool, path):
    with gzip.open(str(path), 'wt', encoding='utf8') as f:
        for i in sorted(pool):
            if not pool[i]:
                f.write(json.dumps([i, None, []]) + '\n')
            for b in sorted(pool[i], key=lambda x: tuple(sorted(x))):
                f.write(json.dumps([i, sorted(b), pool[i][b]], separators=(',', ':')) + '\n')
    return sha256_file(path)


def load_input(path):
    """Public input of one instance: drivers (with cls GW/OD), orders, q (FD prices), theta (true types), B."""
    raw = open(str(path), 'rb').read()
    d = json.loads(raw.decode('utf8'))
    return dict(drivers=d['drivers'], orders=d['orders'], q=d['q'], theta=d['theta'], B=d['B'],
                report_domain=d['report_domain'], sha256=hashlib.sha256(raw).hexdigest(), raw=d)


def pool_size(pool):
    return sum(len(v) for p in pool.values() for v in p.values())
