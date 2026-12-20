"""Python 3.7 preparation worker (needs hica, CPLEX not used).

  gen_inputs.py run3   OUT   regenerate the 60 inputs of alignment sensitivity (40,40), a in {0.5, 0.7}, with the deterministic
                             generator, check the stored fingerprint, save the public input + its R pool (+ K* pool for a check)
  gen_inputs.py rmiss  OUT   R pools of the inputs that have no saved R pool: (80,80) and (80,160), reps 0-4, a = 0.9

Output: OUT/inputs/<key>.json, OUT/R/<key>.R.jsonl.gz (+ .meta.json with sha256), OUT/K/<key>.K.jsonl.gz (run3 only).
Environment: HICA_REPO, HICA_WORK, EXPANDED_CODE as for the Section 4 workers. Resumable (existing outputs skipped)."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), os.environ['EXTRA_CODE']]
import extra_worker as XW  # noqa: E402  (sets sys.path for hica, results_new/code, work)
import pools_sec4 as P  # noqa: E402

E, SJ = XW.E, XW.SJ
storage = E.storage


def save(pool, path, meta):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    h = storage.persist(pool, path)
    back = storage.load_pool(path, h)
    if back != pool:
        raise RuntimeError('roundtrip mismatch')
    meta = dict(meta, pool_sha256=h, pool_size=sum(len(v) for p in pool.values() for v in p.values()))
    Path(str(path) + '.meta.json').write_text(json.dumps(meta), encoding='utf8')
    return meta


def run3(out):
    import hica.data.rq_instances as RI
    from hica.data.rq_instances import theta_range_of
    jobs = json.loads((HERE / 'run3_jobs.json').read_text(encoding='utf8'))
    cfg = HERE / 'rq1_locked_params.json'
    for job in jobs:
        key = job['key']
        done = out / 'R' / (key + '.R.jsonl.gz.meta.json')
        if done.exists():
            continue
        if storage.digest(cfg) != job['rq1_config_sha256']:
            raise RuntimeError('locked config hash differs')
        RI.RQ1_LOCKED = str(cfg)
        d, o, tt, meta, theta, q = SJ.instance(job)
        ident = SJ.fingerprint(d, o, q, theta)
        if ident != job['expected_fingerprint']:
            raise RuntimeError('fingerprint differs for ' + key)
        B = job.get('B', 3)
        rd = list(theta_range_of(d[0]))
        pub = dict(drivers=d, orders=o, q=q, theta=theta, B=B, report_domain=rd, fingerprint=ident, key=key, a=job['a'],
                   rep=job['rep'], cell=job['cell'])
        (out / 'inputs').mkdir(parents=True, exist_ok=True)
        (out / 'inputs' / (key + '.json')).write_text(json.dumps(pub), encoding='utf8')
        t = time.perf_counter()
        R, _ = P.build('R', tt, d, o, q, B, deadline=None)
        tr = time.perf_counter() - t
        t = time.perf_counter()
        K, _ = P.build('Kstar', tt, d, o, q, B, deadline=None)
        tk = time.perf_counter() - t
        save(K, out / 'K' / (key + '.K.jsonl.gz'), dict(key=key, seconds=tk, method='Kstar'))
        m = save(R, out / 'R' / (key + '.R.jsonl.gz'), dict(key=key, seconds=tr, method='R', fingerprint=ident))
        print(json.dumps(dict(key=key, R=m['pool_size'], K=sum(len(v) for p in K.values() for v in p.values()), sec_R=tr, sec_K=tk)), flush=True)


def rmiss(out):
    inputs = Path(os.environ['INPUTS_DIR'])
    for (m, n) in ((80, 80), (80, 160)):
        for rep in range(5):
            name = 'm%d_n%d_rep%02d.json' % (m, n, rep)
            key = 'm%d_n%d_a0.9_r%02d' % (m, n, rep)
            if (out / 'R' / (key + '.R.jsonl.gz.meta.json')).exists():
                continue
            raw = (inputs / name).read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            data = E.input_loader.load(inputs / name, sha)
            t = time.perf_counter()
            R, _ = P.build('R', data['travel_time'], data['drivers'], data['orders'], data['q'], data['B'], deadline=None)
            tr = time.perf_counter() - t
            mm = save(R, out / 'R' / (key + '.R.jsonl.gz'), dict(key=key, seconds=tr, method='R', input_sha256=sha))
            print(json.dumps(dict(key=key, R=mm['pool_size'], sec_R=tr)), flush=True)


if __name__ == '__main__':
    mode, out = sys.argv[1], Path(sys.argv[2])
    {'run3': run3, 'rmiss': rmiss}[mode](out)
