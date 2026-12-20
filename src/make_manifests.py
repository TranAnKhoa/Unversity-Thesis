"""Manifests derived from earlier stages (any Python >= 3.7, standard library only).

  make_manifests.py gen_e1 GEN_DIR OUT.json      E1 manifest rows for the regenerated inputs (a = 0.5, 0.7) and the R pools
                                                 generated for the first five reps of (80,80) and (80,160)
  make_manifests.py postbid E1_MANIFEST... --e1out DIR --out OUT.json
                                                 post-bid manifest (E2/E3: all inputs a = 0.9 of the 4 cells; E4: (40,40)
                                                 for a = 0.5, 0.7, 0.9) from the pools written by run_e1.py
"""
import json
import sys
from pathlib import Path


ALL = '--all' in sys.argv


def gen_e1(gen, out):
    gen = Path(gen)
    rows = []
    for meta in sorted((gen / 'R').glob('*.R.jsonl.gz.meta.json')):
        m = json.loads(meta.read_text(encoding='utf8'))
        key = m['key']
        if not key.startswith('r3_') and not ALL:
            continue          # R pools of (80,80)/(80,160) reps 0-4 are handled by hand after the main chain
        rp = str(meta)[:-len('.meta.json')]
        parts = key.split('_')
        if key.startswith('r3_'):
            mm, nn, aa, rr = int(parts[1][1:]), int(parts[2][1:]), float(parts[3][1:]), int(parts[4][1:])
            inp = str(gen / 'inputs' / (key + '.json'))
            k1 = str(gen / 'K' / (key + '.K.jsonl.gz'))
            nkey = 'm%d_n%d_a%s_r%02d' % (mm, nn, ('%.1f' % aa), rr)
        else:       # m80_n160_a0.9_r03 : input is the reconstructed Table-4 input
            mm, nn, aa, rr = int(parts[0][1:]), int(parts[1][1:]), 0.9, int(parts[3][1:])
            inp = str(Path(sys.argv[4]) / ('m%d_n%d_rep%02d.json' % (mm, nn, rr)))
            k1 = None
            nkey = key
        rows.append(dict(key=nkey, cell=[mm, nn], a=aa, rep=rr, input_path=inp, R_path=rp, R_sha256=m['pool_sha256'],
                         R_size=m['pool_size'], K1_path=k1))
    Path(out).write_text(json.dumps(rows, indent=1), encoding='utf8')
    print(len(rows), 'rows')


def postbid(manifests, e1out, out, ncell=None):
    e1out = Path(e1out)
    rows = []
    for mf in manifests:
        for j in json.loads(Path(mf).read_text(encoding='utf8')):
            key = j['key']
            k2 = e1out / 'pools' / (key + '.K2.jsonl.gz')
            k1 = e1out / 'pools' / (key + '.K1.jsonl.gz')
            if not (k2.exists() and k1.exists()):
                continue
            cell = tuple(j['cell'])
            pools = dict(K1=str(k1), K2=str(k2), R=j['R_path'])
            if j['a'] == 0.9 and cell in ((20, 40), (40, 40), (40, 80), (80, 80)):
                order = ['K2', 'K1', 'R'] if cell in ((20, 40), (40, 40)) else ['K2', 'K1']
                rows.append(dict(key=key, cell=list(cell), a=j['a'], input_path=j['input_path'], pools=pools, order=order,
                                 profile_list=list(range(10))))
            if cell == (40, 40):    # E4: true types reported truthfully, pool K*^2 (a = 0.5, 0.7, 0.9)
                rows.append(dict(key=key + '_E4', cell=list(cell), a=j['a'], input_path=j['input_path'], pools=pools,
                                 order=['K2'], profile_list=['T']))
    Path(out).write_text(json.dumps(rows, indent=1), encoding='utf8')
    print(len(rows), 'postbid jobs')


def e56(manifests, e56out, out):
    """Post-bid jobs for E5 (K*(cap) pools, reports = input types) and E6 (strict / lex / R, reports drawn from the menu)."""
    e56out = Path(e56out)
    menus = {'T3': [[0.45, 18.0], [0.45, 21.5], [0.45, 25.0]],
             'T5': [[0.45, 18.0], [0.45, 19.75], [0.45, 21.5], [0.45, 23.25], [0.45, 25.0]],
             'T3xA3': [[a, b] for b in (18.0, 21.5, 25.0) for a in (0.38, 0.53, 0.68)]}
    rows = []
    for mf in manifests:
        for j in json.loads(Path(mf).read_text(encoding='utf8')):
            key, cell = j['key'], tuple(j['cell'])
            if j['a'] != 0.9 or cell not in ((40, 40), (80, 80)):
                continue
            pd = e56out / 'pools_e56'
            caps = ['25', '30', '40', '60', 'inf']
            if all((pd / ('%s.Kc%s.jsonl.gz' % (key, c))).exists() for c in caps):
                rows.append(dict(key=key + '_E5', seed_key=key, cell=list(cell), a=0.9, input_path=j['input_path'],
                                 pools=dict(('Kc' + c, str(pd / ('%s.Kc%s.jsonl.gz' % (key, c)))) for c in caps),
                                 order=['Kc' + c for c in caps], profile_list=['T'], rep_kind='theta', tags=dict(e5=True)))
            if cell == (40, 40) and all((pd / ('%s.%s_%s.jsonl.gz' % (key, t, m))).exists() for t in 'SX' for m in menus):
                for m, pts in menus.items():
                    rows.append(dict(key='%s_E6_%s' % (key, m), seed_key=key + '_' + m, cell=list(cell), a=0.9,
                                     input_path=j['input_path'], menu=pts, rep_kind='menu', profile_list=list(range(10)),
                                     pools=dict(R=j['R_path'], S=str(pd / ('%s.S_%s.jsonl.gz' % (key, m))),
                                                X=str(pd / ('%s.X_%s.jsonl.gz' % (key, m)))),
                                     order=['X', 'S', 'R'], tags=dict(menu_name=m)))
    Path(out).write_text(json.dumps(rows, indent=1), encoding='utf8')
    print(len(rows), 'E5/E6 post-bid jobs')


if __name__ == '__main__':
    if sys.argv[1] == 'e56':
        args = sys.argv[2:]
        e56([a for a in args if a.endswith('.json') and a != args[args.index('--out') + 1]], args[args.index('--e56out') + 1],
            args[args.index('--out') + 1])
    elif sys.argv[1] == 'gen_e1':
        gen_e1(sys.argv[2], sys.argv[3])      # argv[4] = folder with the reconstructed Table-4 inputs
    else:
        args = sys.argv[2:]
        e1out = args[args.index('--e1out') + 1]
        out = args[args.index('--out') + 1]
        postbid([a for a in args if a.endswith('.json') and a != out], e1out, out)
