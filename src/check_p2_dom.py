"""Guide 1.1 / Proposition p:p2-dom: the Pareto pool R built from (K, W) is the same as the Pareto pool built from (L, W),
L = K / kappa (kappa > 0 is a positive scaling of the first coordinate).

  python check_p2_dom.py --manifest manifest.json --out OUT --reps 0,1,2,3,4

For every input with a saved R pool and rep in --reps: per bundle, exact dominance sweep in (K, W) and in (L, W) (no tolerance:
j dominates i when K_j <= K_i, W_j <= W_i and at least one is strict). The check passes when
  (1) no route of R is dominated in (K, W) and none in (L, W),
  (2) the sets of dominated routes coincide (both empty),
  (3) the pool written with L = K / kappa (hex floats) has the same number of routes as R.
It also writes the sha256 of a canonical serialisation of both pools (driver, bundle, first coordinate hex, W hex).
Output: OUT/p2dom/<key>.json, and a summary line per input."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pool_io  # noqa: E402

KAPPA = 0.45


def dominated_count(pts):
    """Exact dominance sweep in 2D. pts: [(x, W)]; returns the number of routes dominated by another route
    (equal copies are not dominated: they are counted separately as duplicates)."""
    order = sorted(range(len(pts)), key=lambda i: (pts[i][1], pts[i][0]))
    best_x = float('inf')
    dom = dup = 0
    prev = None
    for i in order:
        x, w = pts[i]
        if prev is not None and (x, w) == prev:
            dup += 1
            continue
        if best_x <= x:
            dom += 1                    # an earlier route has W' <= W and x' <= x, and the two points differ
        else:
            best_x = x
        prev = (x, w)
    return dom, dup


def canon_sha(pool, scale):
    h = hashlib.sha256()
    for i in sorted(pool):
        for S in sorted(pool[i], key=lambda s: tuple(sorted(s))):
            h.update(('%s|%s|' % (i, ','.join(sorted(S)))).encode('utf8'))
            for (K, W) in pool[i][S]:
                x = K / scale if scale else K
                h.update((float(x).hex() + ',' + float(W).hex() + ';').encode('utf8'))
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--reps', default='0,1,2,3,4')
    ap.add_argument('--keys', default='')
    a = ap.parse_args()
    reps = set(int(x) for x in a.reps.split(','))
    jobs = json.loads(Path(a.manifest).read_text(encoding='utf8'))
    jobs = [j for j in jobs if j['rep'] in reps and j['a'] == 0.9]
    if a.keys:
        jobs = [j for j in jobs if j['key'] in set(a.keys.split(','))]
    out = Path(a.out) / 'p2dom'
    out.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        f = out / (j['key'] + '.json')
        if f.exists():
            continue
        R = pool_io.load_pool(j['R_path'], j.get('R_sha256'))
        n = domK = domL = dupK = dupL = nb = 0
        for i, bundles in R.items():
            for S, rts in bundles.items():
                nb += 1
                n += len(rts)
                dK, uK = dominated_count(rts)
                dL, uL = dominated_count([(K / KAPPA, W) for (K, W) in rts])
                domK, domL, dupK, dupL = domK + dK, domL + dL, dupK + uK, dupL + uL
        row = dict(key=j['key'], cell=j['cell'], rep=j['rep'], routes=n, bundles=nb, dominated_KW=domK, dominated_LW=domL,
                   duplicates_KW=dupK, duplicates_LW=dupL, sha256_pool_KW=canon_sha(R, None),
                   sha256_pool_LW=canon_sha(R, KAPPA), R_file_sha256=j.get('R_sha256'),
                   passed=(domK == 0 and domL == 0 and dupK == dupL))
        f.write_text(json.dumps(row), encoding='utf8')
        print('%s routes=%d dominated K,W=%d L,W=%d duplicates=%d/%d passed=%s' % (
            j['key'], n, domK, domL, dupK, dupL, row['passed']), flush=True)


if __name__ == '__main__':
    main()
