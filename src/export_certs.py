"""Certificates of K*^2 -> one table, plus the optimum-kind statistics of K*^2 and of K*^2 \\ K*^1.

  python export_certs.py --out OUT --dest results/part2_part3 [--parquet-path DIR_WITH_PYARROW]

Reads OUT/certs/<key>.csv.gz (written by run_e1.py: driver, bundle, K_hex, W_hex, a_star, b_star, t_star, kind) and, to flag
the routes that are NOT in K*^1, OUT/pools/<key>.K1.jsonl.gz. Writes
  dest/certificates_K2.parquet   (or dest/certificates_K2.csv.gz when pyarrow is not importable)
          columns: key, cell_m, cell_n, a, rep, driver, bundle, K, W, a_star, b_star, t_star, kind, in_K1
  dest/cert_summary.json         {key: {all: {corner, edge, interior}, new: {...}, n_cert, n_new}}
The exact (Fraction) re-check of a random sample of certificates is done by recheck_certs.py."""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pool_io  # noqa: E402

COLS = ['key', 'cell_m', 'cell_n', 'a', 'rep', 'driver', 'bundle', 'K', 'W', 'a_star', 'b_star', 't_star', 'kind', 'in_K1']


def rows_of(out, e1):
    key = e1['key']
    cf = out / 'certs' / (key + '.csv.gz')
    k1f = out / 'pools' / (key + '.K1.jsonl.gz')
    if not cf.exists():
        return
    K1 = set()
    if k1f.exists():
        for i, bundles in pool_io.load_pool(k1f).items():
            for S, rts in bundles.items():
                for (K, W) in rts:
                    K1.add((i, frozenset(S), K, W))
    with gzip.open(str(cf), 'rt', encoding='utf8', newline='') as f:
        for r in csv.DictReader(f):
            K, W = float.fromhex(r['K_hex']), float.fromhex(r['W_hex'])
            S = frozenset(r['bundle'].split('|')) if r['bundle'] else frozenset()
            yield [key, e1['cell'][0], e1['cell'][1], e1['a'], e1['rep'], r['driver'], r['bundle'], K, W,
                   float(r['a_star']), float(r['b_star']), float(r['t_star']), r['kind'], (r['driver'], S, K, W) in K1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--dest', required=True)
    ap.add_argument('--parquet-path', default='')
    a = ap.parse_args()
    out, dest = Path(a.out), Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    if a.parquet_path:
        sys.path.insert(0, a.parquet_path)
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except Exception:
        pa = pq = None
    e1s = [json.loads(p.read_text(encoding='utf8')) for p in sorted((out / 'e1').glob('*.json'))]
    summ = {}
    writer = None
    fallback = None
    schema = None
    n_total = 0
    if pq is None:
        fallback = gzip.open(str(dest / 'certificates_K2.csv.gz'), 'wt', encoding='utf8', newline='')
        wcsv = csv.writer(fallback)
        wcsv.writerow(COLS)
    for e1 in e1s:
        cnt = {'all': {'corner': 0, 'edge': 0, 'interior': 0}, 'new': {'corner': 0, 'edge': 0, 'interior': 0}}
        batch = []
        for r in rows_of(out, e1):
            cnt['all'][r[12]] += 1
            if not r[13]:
                cnt['new'][r[12]] += 1
            batch.append(r)
        summ[e1['key']] = dict(cnt, n_cert=len(batch), n_new=sum(cnt['new'].values()))
        n_total += len(batch)
        if not batch:
            continue
        if pq is not None:
            cols = list(zip(*batch))
            table = pa.table({c: list(v) for c, v in zip(COLS, cols)})
            if writer is None:
                schema = table.schema
                writer = pq.ParquetWriter(str(dest / 'certificates_K2.parquet'), schema, compression='zstd')
            writer.write_table(table)
        else:
            wcsv.writerows(batch)
        print(e1['key'], len(batch), flush=True)
    if writer is not None:
        writer.close()
    if fallback is not None:
        fallback.close()
    (dest / 'cert_summary.json').write_text(json.dumps(summ, indent=1), encoding='utf8')
    print('certificates: %d rows, %s' % (n_total, 'parquet' if pq is not None else 'csv.gz (pyarrow not available)'))


if __name__ == '__main__':
    main()
