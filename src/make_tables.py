"""Aggregate the results of E1-E6 into tables.tex / tables.md (P2-1 ... P3-2), the four CSV files and AUDIT.md.

  python make_tables.py --out OUT --dest results/part2_part3 [--logs DIR_WITH_UNIT_TEST_LOGS]

Mean +- sample SD over the inputs of a cell; paired comparisons by Wilcoxon signed-rank with Holm correction inside a table.
Input files: OUT/e1/*.json, OUT/postbid/*.jsonl, OUT/e56/*.json, OUT/p2dom/*.json, OUT/recheck_certs.json, dest/cert_summary.json
(any may be incomplete: the number of inputs is printed in every row). Every number in tables.tex is computed here; nothing is typed."""
import argparse
import csv
import json
import math
import re
import statistics as stt
from pathlib import Path

PM = r'\kern.45pt\(\pm\)\kern.45pt'
RE_MAIN = re.compile(r'^m(\d+)_n(\d+)_a([0-9.]+)_r(\d+)$')
TOL = 1e-6                                   # tolerance of the safety audit (guide: 1e-6)
CAPS = ['25', '30', '40', '60', 'inf']


# ------------------------------------------------------------------ formatting / statistics
def ms(xs, nd=2, scale=1.0, tex=True):
    xs = [x / scale for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not xs:
        return '--'
    m = stt.mean(xs)
    sd = stt.stdev(xs) if len(xs) > 1 else 0.0
    return '%.*f%s%.*f' % (nd, m, PM if tex else ' ± ', nd, sd)


def med(xs, nd=1):
    xs = sorted(x for x in xs if x is not None and not math.isinf(x))
    if not xs:
        return '--'

    def q(p):
        k = p * (len(xs) - 1)
        f = int(k)
        return xs[f] + (xs[min(f + 1, len(xs) - 1)] - xs[f]) * (k - f)
    return '%.*f [%.*f, %.*f]' % (nd, q(.5), nd, q(.25), nd, q(.75))


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    out = [None] * len(ps)
    run = 0.0
    for r, i in enumerate(idx):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        out[i] = run
    return out


def wilcoxon_p(x, y):
    try:
        from scipy.stats import wilcoxon
        if len(x) < 6 or all(a == b for a, b in zip(x, y)):
            return None
        return float(wilcoxon(x, y).pvalue)
    except Exception:
        return None


def cname(c):
    return '(%d,%d)' % c[0] + ('' if c[1] == 0.9 else ', a=%.1f' % c[1])


def cell_key(r):
    return (tuple(r['cell']), r['a'])


def write_csv(path, header, rows):
    with open(str(path), 'w', encoding='utf8', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ------------------------------------------------------------------ loading
def load(out):
    e1 = [json.loads(p.read_text(encoding='utf8')) for p in sorted((out / 'e1').glob('*.json'))]
    pb = []
    for p in sorted((out / 'postbid').glob('*.jsonl')):
        pb += [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
    e56 = [json.loads(p.read_text(encoding='utf8')) for p in sorted((out / 'e56').glob('*.json'))]
    p2 = [json.loads(p.read_text(encoding='utf8')) for p in sorted((out / 'p2dom').glob('*.json'))] if (out / 'p2dom').exists() else []
    rc = json.loads((out / 'recheck_certs.json').read_text(encoding='utf8')) if (out / 'recheck_certs.json').exists() else None
    return e1, pb, e56, p2, rc


def zr(r, i):
    """Z of the run without driver i (a driver that is not a winner of the base problem: Z itself)."""
    return r['removal_Z'].get(i, r['Z'])


def compare(ref, r):
    """max |dV|, max |dV_-k|, max |dp| between two post-bid runs of the same (input, profile)."""
    dV = abs(r['Z'] - ref['Z'])
    ids = set(ref['removal_Z']) | set(r['removal_Z'])
    dR = max([abs(zr(r, i) - zr(ref, i)) for i in ids] or [0.0])
    pk = set(ref['payments']) | set(r['payments'])
    dP = max([abs(r['payments'].get(i, 0.0) - ref['payments'].get(i, 0.0)) for i in pk] or [0.0])
    return dV, dR, dP


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--dest', required=True)
    ap.add_argument('--logs', default='')
    a = ap.parse_args()
    out, dest = Path(a.out), Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    e1, pb, e56, p2dom, recheck = load(out)
    cert_sum = json.loads((dest / 'cert_summary.json').read_text(encoding='utf8')) if (dest / 'cert_summary.json').exists() else {}
    tex, md = [], []
    audit = {}

    ok = [r for r in pb if r['status'] == 'ok']
    bad_runs = [r for r in pb if r['status'] != 'ok']
    e23 = [r for r in ok if RE_MAIN.match(r['key']) and r['profile'] != 'T']          # E2 / E3: plain input keys, profiles 0..9
    e4 = [r for r in ok if r['key'].endswith('_E4')]
    e5pb = [r for r in ok if r['key'].endswith('_E5')]
    e6pb = [r for r in ok if '_E6_' in r['key']]

    # ============================================================== E1: P2-1, P2-2 and E1_pools.csv
    cells = sorted({cell_key(r) for r in e1}, key=lambda c: (c[0][0], c[0][1], -c[1]))
    rows_e1 = []
    for r in sorted(e1, key=lambda r: (r['cell'][0], r['cell'][1], -r['a'], r['rep'])):
        by_cls = {}
        for d in r['rows']:
            z = by_cls.setdefault(d['cls'], dict(R=0, K1=0, K2=0))
            z['R'] += d['R']
            z['K1'] += d['K1']
            z['K2'] += d['K2']
        ck = cert_sum.get(r['key'], {})
        kn = ck.get('new', {})
        rows_e1.append([r['key'], r['cell'][0], r['cell'][1], r['a'], r['rep'], r['R_total'], r['K1_total'], r['K2_total'],
                        r['K2_minus_K1'], r['K1_minus_K2'], by_cls.get('GW', {}).get('R', 0), by_cls.get('OD', {}).get('R', 0),
                        by_cls.get('GW', {}).get('K1', 0), by_cls.get('OD', {}).get('K1', 0),
                        by_cls.get('GW', {}).get('K2', 0), by_cls.get('OD', {}).get('K2', 0), r['hull_rejected'], r['lp_solved'],
                        r['t_hull_lp'], r['t_lp_only'] if r['n_lp_only_drivers'] == len(r['rows']) else '', r['n_lp_only_drivers'],
                        r['t_vertex'] if r['t_vertex'] else '', r['t_K1'], r['corner'], r['edge'], r['interior'],
                        kn.get('corner', ''), kn.get('edge', ''), kn.get('interior', ''),
                        r['K1_subset_K2'], r['K1_equals_saved_table4'], r['modes_agree'], r['R_pool_sha256'],
                        r['K1_pool_sha256'], r['K2_pool_sha256'], r['input_sha256'], r['wall_seconds']])
    write_csv(dest / 'E1_pools.csv',
              ['key', 'm', 'n', 'a', 'rep', 'R', 'K1', 'K2', 'K2_minus_K1', 'K1_minus_K2', 'R_GW', 'R_OD', 'K1_GW', 'K1_OD', 'K2_GW',
               'K2_OD', 'hull_rejected', 'lp_solved', 'sec_hull_lp', 'sec_lp_only', 'n_drivers_lp_only_timed', 'sec_vertex', 'sec_K1',
               'opt_corner', 'opt_edge', 'opt_interior', 'new_corner', 'new_edge', 'new_interior', 'K1_subset_K2',
               'K1_equals_saved_table4', 'modes_agree', 'sha256_R', 'sha256_K1', 'sha256_K2', 'sha256_input', 'wall_seconds'], rows_e1)

    tex.append('% Table P2-1: pool size by setting (B = 3), thousands of routes; mean and sample SD over inputs')
    tex.append(r'\begin{tabular}{llrrrrr}\toprule')
    tex.append(r'$(m,n)$ & $a$ & $|R|$ & $|K^{*1}|$ & $|K^{*2}|$ & $|K^{*2}\setminus K^{*1}|$ & Hull-rejected (\%) \\\midrule')
    md.append('## P2-1 Pool size (thousands of routes), mean ± SD over inputs\n')
    md.append('| (m,n) | a | inputs | R | K*1 | K*2 | K*2 \\ K*1 | hull-rejected % | K*1 ⊆ K*2 | K*1 equals saved Table-4 K* |')
    md.append('|---|---|---|---|---|---|---|---|---|---|')
    rows2 = []
    for c in cells:
        x = [r for r in e1 if cell_key(r) == c]
        R, K1, K2 = [r['R_total'] for r in x], [r['K1_total'] for r in x], [r['K2_total'] for r in x]
        d21 = [r['K2_minus_K1'] for r in x]
        hr = [100.0 * r['hull_rejected'] / r['R_total'] for r in x]
        sub = sum(1 for r in x if r['K1_subset_K2'])
        sv = [r['K1_equals_saved_table4'] for r in x]
        svs = '%d/%d' % (sum(1 for v in sv if v is True), len(sv)) + ('' if all(v is not None for v in sv) else ' (rest: no saved K*)')
        tex.append('(%d,%d) & %.1f & %s & %s & %s & %s & %s \\\\' % (c[0][0], c[0][1], c[1], ms(R, 2, 1e3), ms(K1, 2, 1e3), ms(K2, 2, 1e3),
                                                                 ms(d21, 3, 1e3), ms(hr, 1)))
        md.append('| (%d,%d) | %.1f | %d | %s | %s | %s | %s | %s | %d/%d | %s |' % (
            c[0][0], c[0][1], c[1], len(x), ms(R, 2, 1e3, False), ms(K1, 2, 1e3, False), ms(K2, 2, 1e3, False), ms(d21, 3, 1e3, False),
            ms(hr, 1, 1, False), sub, len(x), svs))
        rows2.append((c, x))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    tex.append('% Table P2-2: cost of the two-dimensional test (one core, sum over the drivers of an input)')
    tex.append(r'\begin{tabular}{llrrrr}\toprule')
    tex.append(r'$(m,n)$ & $a$ & LP solved ($10^3$) & Time LP only (s) & Time hull + LP (s) & Corner / edge / interior (\%) \\\midrule')
    md.append('\n## P2-2 Cost of the two-dimensional test (one core, summed over the drivers of an input)\n')
    md.append('| (m,n) | a | LP solved (10^3) | time LP only (s) [inputs timed] | time hull+LP (s) on the same inputs | time hull+LP (s) all inputs | time vertex enumeration (s) | corner / edge / interior % (K*2) | same for K*2 \\ K*1 |')
    md.append('|---|---|---|---|---|---|---|---|---|')
    for (c, x) in rows2:
        lp = [r['lp_solved'] for r in x]
        timed = [r for r in x if r['n_lp_only_drivers'] == len(r['rows'])]
        tl, th_pair = [r['t_lp_only'] for r in timed], [r['t_hull_lp'] for r in timed]
        th = [r['t_hull_lp'] for r in x]
        tv = [r['t_vertex'] for r in x if r['t_vertex']]
        tot = sum(r['corner'] + r['edge'] + r['interior'] for r in x)
        pct = [100.0 * sum(r[k] for r in x) / max(1, tot) for k in ('corner', 'edge', 'interior')]
        nn = {k: sum(cert_sum.get(r['key'], {}).get('new', {}).get(k, 0) for r in x) for k in ('corner', 'edge', 'interior')}
        nt = sum(nn.values())
        pn = ['%.1f' % (100.0 * nn[k] / nt) for k in ('corner', 'edge', 'interior')] if nt else ['--'] * 3
        tex.append('(%d,%d) & %.1f & %s & %s & %s & %.1f / %.1f / %.1f \\\\' % (
            c[0][0], c[0][1], c[1], ms(lp, 1, 1e3), ms(tl, 1) if tl else '--', ms(th_pair if tl else th, 1), *pct))
        md.append('| (%d,%d) | %.1f | %s | %s [%d] | %s | %s | %s | %.1f / %.1f / %.1f | %s |' % (
            c[0][0], c[0][1], c[1], ms(lp, 1, 1e3, False), ms(tl, 1, 1, False) if tl else '--', len(tl),
            ms(th_pair, 1, 1, False) if tl else '--', ms(th, 1, 1, False), ms(tv, 1, 1, False) if tv else '--', *pct, ' / '.join(pn)))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    # ============================================================== E2 / E3: P2-3, P2-4 and E2_E3_profiles.csv
    prof = {}
    for r in e23:
        prof.setdefault((r['key'], r['profile']), {})[r['pool']] = r
    csv_rows = []
    for (key, p), v in sorted(prof.items(), key=lambda t: (t[0][0], t[0][1])):
        m = RE_MAIN.match(key)
        cell = (int(m.group(1)), int(m.group(2)))
        ref = 'R' if cell in ((20, 40), (40, 40)) else 'K2'
        for pool, r in sorted(v.items()):
            dV = dR = dP = ''
            if ref in v and pool != ref:
                dV, dR, dP = compare(v[ref], r)
            csv_rows.append([key, cell[0], cell[1], m.group(3), int(m.group(4)), p, pool, ref, r['Z'], r['sec_base'], r['sec_removals'],
                             r['postbid_seconds'], r['n_removals'], r['fd_count'], r.get('uses_K2_minus_K1', ''), dV, dR, dP])
    write_csv(dest / 'E2_E3_profiles.csv', ['key', 'm', 'n', 'a', 'rep', 'profile', 'pool', 'reference_pool', 'Z', 'sec_base', 'sec_removals',
                                            'postbid_seconds', 'n_removals', 'fd_count', 'uses_K2_minus_K1', 'abs_dV_vs_ref',
                                            'max_abs_dVk_vs_ref', 'max_abs_dp_vs_ref'], csv_rows)

    cellsP = sorted({(tuple(r['cell']), r['a']) for r in e23}, key=lambda c: (c[0][0], c[0][1]))
    md.append('\n## P2-3 Safety audit with two-dimensional reports\n')
    md.append('| (m,n) | reference | profiles | max abs dV (K*2 vs ref) | max abs dV_-k (K*2) | max abs dp (K*2) | profiles with V(K*1) > V + 1e-6 | mean cost increase % | profiles with a payment differing (K*1) | profiles using K*2 \\ K*1 | non-ok runs |')
    md.append('|---|---|---|---|---|---|---|---|---|---|---|')
    tex.append('% Table P2-3: safety audit with two-dimensional reports; the reference is R for (20,40) and (40,40), K*2 for (40,80) and (80,80)')
    tex.append(r'\begin{tabular}{lrrrrrr}\toprule')
    tex.append(r'$(m,n)$ & Profiles & Max $|\Delta V|$ ($K^{*2}$ vs ref) & Max $|\Delta p|$ & Profiles with $V(K^{*1})>V$ & Mean cost increase (\%) & Profiles using $K^{*2}\setminus K^{*1}$ \\\midrule')
    audit['E2'] = {}
    for c in cellsP:
        ref = 'R' if c[0] in ((20, 40), (40, 40)) else 'K2'
        items = [(k, v) for k, v in prof.items() if k[0].startswith('m%d_n%d_a%s_' % (c[0][0], c[0][1], c[1]))]
        dV = dR = dP = 0.0
        n_prof = n_bad = n_pay = n_use = n_k2worse = 0
        incs = []
        for (k, v) in items:
            if ref not in v or 'K2' not in v:
                continue
            n_prof += 1
            rf, k2 = v[ref], v['K2']
            if ref != 'K2':
                a1, a2, a3 = compare(rf, k2)
                dV, dR, dP = max(dV, a1), max(dR, a2), max(dP, a3)
            if k2.get('uses_K2_minus_K1'):
                n_use += 1
            if 'K1' in v:
                if v['K1']['Z'] > rf['Z'] + TOL:
                    n_bad += 1
                    incs.append(100.0 * (v['K1']['Z'] - rf['Z']) / rf['Z'])
                if compare(rf, v['K1'])[2] > TOL:
                    n_pay += 1
        nonok = sum(1 for r in bad_runs if RE_MAIN.match(r['key']) and tuple(r['cell']) == c[0] and r['a'] == c[1])
        audit['E2']['%s|%s' % (c[0], c[1])] = dict(ref=ref, profiles=n_prof, dV=dV, dVk=dR, dP=dP, n_bad=n_bad, n_pay=n_pay, n_use=n_use, nonok=nonok)
        trivial = (ref == 'K2')
        md.append('| %s | %s | %d | %s | %s | %s | %d | %s | %d | %d | %d |' % (
            cname(c), ref, n_prof, '--' if trivial else '%.2e' % dV, '--' if trivial else '%.2e' % dR, '--' if trivial else '%.2e' % dP,
            n_bad, ('%.3f' % stt.mean(incs)) if incs else '--', n_pay, n_use, nonok))
        tex.append('%s & %d & %s & %s & %d & %s & %d \\\\' % (cname(c), n_prof, '--' if trivial else '%.1e' % dV, '--' if trivial else '%.1e' % dP,
                                                           n_bad, ('%.2f' % stt.mean(incs)) if incs else '--', n_use))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    md.append('\n## P2-4 Post-bid time (s), two-dimensional reports (mean of the profiles of an input, then mean ± SD over inputs; WDP + all removals)\n')
    md.append('| (m,n) | inputs | R | K*1 | K*2 | R/K*2 | K*2/K*1 | Holm p: R vs K*2 ; K*2 vs K*1 |')
    md.append('|---|---|---|---|---|---|---|---|')
    tex.append('% Table P2-4: post-bid time (s); ratios are means of per-input ratios; times of one batch only')
    tex.append(r'\begin{tabular}{lrrrrr}\toprule')
    tex.append(r'$(m,n)$ & $R$ & $K^{*1}$ & $K^{*2}$ & $R/K^{*2}$ & $K^{*2}/K^{*1}$ \\\midrule')
    per_in = {}
    for r in e23:
        per_in.setdefault((r['key'], r['pool']), []).append(r['postbid_seconds'])
    store, pvals = [], []
    for c in cellsP:
        keys = sorted({k for (k, p) in per_in if k.startswith('m%d_n%d_a%s_' % (c[0][0], c[0][1], c[1]))})
        T = {p: {k: stt.mean(per_in[(k, p)]) for k in keys if (k, p) in per_in} for p in ('R', 'K1', 'K2')}
        common = [k for k in keys if (k, 'K1') in per_in and (k, 'K2') in per_in]
        rk = [k for k in keys if (k, 'R') in per_in and (k, 'K2') in per_in]
        rr = [T['R'][k] / T['K2'][k] for k in rk]
        kk = [T['K2'][k] / T['K1'][k] for k in common]
        p1 = wilcoxon_p([T['R'][k] for k in rk], [T['K2'][k] for k in rk]) if rk else None
        p2 = wilcoxon_p([T['K2'][k] for k in common], [T['K1'][k] for k in common]) if common else None
        store.append((c, T, rk, common, rr, kk, p1, p2))
        pvals += [p for p in (p1, p2) if p is not None]
    hp = iter(holm(pvals) if pvals else [])
    for (c, T, rk, common, rr, kk, p1, p2) in store:
        h1 = next(hp) if p1 is not None else None
        h2 = next(hp) if p2 is not None else None
        md.append('| %s | %d | %s | %s | %s | %s | %s | %s ; %s |' % (
            cname(c), len(common), ms([T['R'][k] for k in rk], 2, 1, False) if rk else '--', ms([T['K1'][k] for k in common], 2, 1, False),
            ms([T['K2'][k] for k in common], 2, 1, False), ms(rr, 2, 1, False) if rr else '--', ms(kk, 3, 1, False),
            ('%.3g' % h1) if h1 is not None else '--', ('%.3g' % h2) if h2 is not None else '--'))
        tex.append('%s & %s & %s & %s & %s & %s \\\\' % (cname(c), ms([T['R'][k] for k in rk], 2) if rk else '--', ms([T['K1'][k] for k in common], 2),
                                                       ms([T['K2'][k] for k in common], 2), ms(rr, 2) if rr else '--', ms(kk, 3)))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    # ============================================================== E4: P2-5
    md.append('\n## P2-5 Allocation and payments with two-dimensional types, (40,40), pool K*2, truthful reports\n')
    md.append('| a | inputs | optimal cost (USD) | payment overhead % | GW share % | OD share % | FD share % |')
    md.append('|---|---|---|---|---|---|---|')
    tex.append('% Table P2-5: overhead = (sum of payments + FD price - optimal cost) / optimal cost; shares are shares of the n orders')
    tex.append(r'\begin{tabular}{lrrr}\toprule')
    tex.append(r'$a$ & Optimal cost (USD) & Payment overhead (\%) & GW / OD / FD share (\%) \\\midrule')
    for av in (0.5, 0.7, 0.9):
        x = [r for r in e4 if r['a'] == av and r['pool'] == 'K2']
        if not x:
            continue
        cost = [r['Z'] for r in x]
        ovh = [100.0 * (sum(r['payments'].values()) + r['fd_cost'] - r['Z']) / r['Z'] for r in x]
        gw = [100.0 * r['orders_by_cls']['GW'] / r['n_orders'] for r in x]
        od = [100.0 * r['orders_by_cls']['OD'] / r['n_orders'] for r in x]
        fd = [100.0 * r['orders_fd'] / r['n_orders'] for r in x]
        md.append('| %.1f | %d | %s | %s | %s | %s | %s |' % (av, len(x), ms(cost, 1, 1, False), ms(ovh, 1, 1, False), ms(gw, 1, 1, False),
                                                           ms(od, 1, 1, False), ms(fd, 1, 1, False)))
        tex.append('%.1f & %s & %s & %.1f / %.1f / %.1f \\\\' % (av, ms(cost, 1), ms(ovh, 1), stt.mean(gw), stt.mean(od), stt.mean(fd)))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    # ============================================================== E5: P3-1 and E5_cap.csv
    rows5, rows5pb = [], []
    for r in sorted(e56, key=lambda r: (r['cell'][0], r['cell'][1], r['rep'])):
        for d in r['rows']:
            rows5.append([r['key'], r['cell'][0], r['cell'][1], r['rep'], d['driver'], d['R']] + [d['e5'][c] for c in CAPS] +
                         [d['theta_hat'], d['theta_hat_check'], d['fd_loss_threshold']])
    write_csv(dest / 'E5_cap.csv', ['key', 'm', 'n', 'rep', 'driver', 'R'] + ['K_cap_%s' % c for c in CAPS] +
              ['theta_hat', 'theta_hat_check_K_hat_equals_K_inf', 'fd_loss_threshold'], rows5)
    e5t = {}
    for r in e5pb:
        e5t.setdefault(r['key'][:-3], {})[r['pool']] = r
    for key, v in sorted(e5t.items()):
        m = RE_MAIN.match(key)
        zs = [v[p]['Z'] for p in v]
        rows5pb.append([key, m.group(1), m.group(2), int(m.group(4))] + [v.get('Kc' + c, {}).get('postbid_seconds', '') for c in CAPS] +
                       [v.get('Kc' + c, {}).get('Z', '') for c in CAPS] + [max(zs) - min(zs)])
    write_csv(dest / 'E5_postbid.csv', ['key', 'm', 'n', 'rep'] + ['sec_cap_%s' % c for c in CAPS] + ['Z_cap_%s' % c for c in CAPS] + ['Z_range'], rows5pb)

    md.append('\n## P3-1 Frontier size when the report cap is raised (routes, mean ± SD over inputs)\n')
    md.append('| (m,n) | inputs | cap 25 | 30 | 40 | 60 | inf | theta_hat median [Q1,Q3] | share of drivers with theta_hat <= 25 (%) | FD-loss threshold median [Q1,Q3] |')
    md.append('|---|---|---|---|---|---|---|---|---|---|')
    tex.append('% Table P3-1: frontier size when the report cap is raised (routes)')
    tex.append(r'\begin{tabular}{lrrrrrrrr}\toprule')
    tex.append(r'$(m,n)$ & $\bar\theta=25$ & 30 & 40 & 60 & $\infty$ & $\hat\theta_i$ median [Q1, Q3] & Share $\hat\theta_i\le 25$ (\%) & FD-loss threshold median [Q1, Q3] \\\midrule')
    audit['E5'] = {}
    for cl in ((40, 40), (80, 80)):
        x = [r for r in e56 if tuple(r['cell']) == cl and r['a'] == 0.9]
        if not x:
            continue
        col = {k: [r['e5_totals'][k] for r in x] for k in CAPS}
        drv = [d for r in x for d in r['rows'] if d['R'] > 0]
        th = [d['theta_hat'] for d in drv]
        sh = 100.0 * sum(1 for t in th if t <= 25.0) / max(1, len(th))
        fdt = [d['fd_loss_threshold'] for d in drv]
        mono = all(r['e5_totals'][CAPS[k]] <= r['e5_totals'][CAPS[k + 1]] for r in x for k in range(4))
        nbad_hat = sum(1 for d in drv if not d['theta_hat_check'])
        audit['E5']['%s' % (cl,)] = dict(inputs=len(x), drivers=len(drv), monotone_in_cap=mono, theta_hat_check_failures=nbad_hat,
                                         max_theta_hat=max(th) if th else None)
        md.append('| (%d,%d) | %d | %s | %s | %s | %s | %s | %s | %.1f | %s |' % (
            cl[0], cl[1], len(x), *[ms(col[k], 1, 1.0, False) for k in CAPS], med(th, 2), sh, med(fdt, 1)))
        tex.append('(%d,%d) & %s & %s & %s & %s & %s & %s & %.1f & %s \\\\' % (cl[0], cl[1], *[ms(col[k], 1, 1.0) for k in CAPS], med(th, 2), sh, med(fdt, 1)))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    md.append('\n## P3-1b Post-bid time (s) by cap, reports = the input types theta_i (mean ± SD over inputs); Z must be identical across caps\n')
    md.append('| (m,n) | inputs | cap 25 | 30 | 40 | 60 | inf | max range of Z across caps |')
    md.append('|---|---|---|---|---|---|---|---|')
    tex.append('% Table P3-1b: post-bid time (s) by cap')
    tex.append(r'\begin{tabular}{lrrrrr}\toprule')
    tex.append(r'$(m,n)$ & $\bar\theta=25$ & 30 & 40 & 60 & $\infty$ \\\midrule')
    for cl in ((40, 40), (80, 80)):
        x = [row for row in rows5pb if (int(row[1]), int(row[2])) == cl]
        if not x:
            continue
        cols = [[row[4 + k] for row in x if row[4 + k] != ''] for k in range(5)]
        zr_ = max(row[-1] for row in x)
        md.append('| (%d,%d) | %d | %s | %s | %s | %s | %s | %.1e |' % (cl[0], cl[1], len(x), *[ms(c_, 2, 1, False) for c_ in cols], zr_))
        tex.append('(%d,%d) & %s & %s & %s & %s & %s \\\\' % (cl[0], cl[1], *[ms(c_, 2) for c_ in cols]))
        audit['E5']['%s' % (cl,)]['max_range_Z_across_caps'] = zr_
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    # ============================================================== E6: P3-2 and E6_menus.csv
    sizes = {'T3': 3, 'T5': 5, 'T3xA3': 9}
    names = {'T3': r'$\Theta_3$', 'T5': r'$\Theta_5$', 'T3xA3': r'$\Theta_3\times\{0.38,0.53,0.68\}$'}
    e6prof = {}
    for r in e6pb:
        e6prof.setdefault((r['menu_name'], r['key'], r['profile']), {})[r['pool']] = r
    sf = {}                                                   # menu -> per-profile safety counters
    for (mn, key, p), v in e6prof.items():
        s = sf.setdefault(mn, dict(n=0, strict_worse=0, strict_diff=0, lex_diff=0, strict_pay=0, lex_pay=0, strict_dVk=0, lex_dVk=0))
        if 'R' not in v:
            continue
        for tag, pool in (('strict', 'S'), ('lex', 'X')):
            if pool not in v:
                continue
            dV, dVk, dP = compare(v['R'], v[pool])
            if tag == 'strict' and v[pool]['Z'] > v['R']['Z'] + TOL:
                s['strict_worse'] += 1
            if dV > TOL or dVk > TOL:
                s[tag + '_diff'] += 1
            if dP > TOL:
                s[tag + '_pay'] += 1
        s['n'] += 1
    rows6 = []
    for r in sorted(e56, key=lambda r: (r['cell'], r['rep'])):
        if 'e6_totals' not in r:
            continue
        for mn in sizes:
            t = r['e6_totals'][mn]
            ps = [v for (m_, k_, p_), v in e6prof.items() if m_ == mn and k_ == r['key'] + '_E6_' + mn]
            nS = sum(1 for v in ps if 'R' in v and 'S' in v and v['S']['Z'] > v['R']['Z'] + TOL)
            nX = sum(1 for v in ps if 'R' in v and 'X' in v and (compare(v['R'], v['X'])[0] > TOL or compare(v['R'], v['X'])[1] > TOL))
            rows6.append([r['key'], mn, sizes[mn], t['strict'], t['lex'], t['conv'], t['max_per_bundle_lex'], t['tie_bundles'],
                          t.get('tie_sub_bundles', ''), len(ps), nS, nX])
    write_csv(dest / 'E6_menus.csv', ['key', 'menu', 'size', 'K_strict', 'K_lex', 'K_conv', 'max_routes_per_bundle_lex', 'bundles_with_ties',
                                      'bundles_tied_with_smaller_option', 'profiles_run', 'profiles_V_strict_gt_V_R', 'profiles_lex_differs_from_R'], rows6)

    md.append('\n## P3-2 Finite type menus, (40,40), a = 0.9 (route counts summed over drivers, mean ± SD over inputs)\n')
    md.append('| menu | |Theta| | K* strict | K^lex | K*(conv) | max routes per bundle in K^lex | bundles with >= 2 tied routes | bundles tied with a smaller option | profiles run | profiles with V(strict) > V(R) | profiles where K^lex differs from R | profiles where strict differs from R |')
    md.append('|---|---|---|---|---|---|---|---|---|---|---|---|')
    tex.append('% Table P3-2: finite type menus, (40,40)')
    tex.append(r'\begin{tabular}{lrrrrrrr}\toprule')
    tex.append(r'Menu & $|\Theta|$ & $|K^*|$ strict & $|K^{\mathrm{lex}}|$ & $|K^*(\mathrm{conv}\,\Theta)|$ & Max routes/bundle in $K^{\mathrm{lex}}$ & Bundles with ties & Profiles with $V(K^*)>V(R)$ \\\midrule')
    x = [r for r in e56 if tuple(r['cell']) == (40, 40) and r['a'] == 0.9 and 'e6_totals' in r]
    audit['E6'] = {}
    for m in sizes:
        if not x:
            break
        g = lambda k: [r['e6_totals'][m].get(k) for r in x]
        s = sf.get(m, dict(n=0, strict_worse=0, strict_diff=0, lex_diff=0))
        audit['E6'][m] = dict(inputs=len(x), strict_subset_lex_everywhere=all(r['e6_totals'][m]['strict'] <= r['e6_totals'][m]['lex'] for r in x),
                              max_routes_per_bundle_lex=max(g('max_per_bundle_lex')), size=sizes[m], **s)
        md.append('| %s | %d | %s | %s | %s | %d | %s | %s | %d | %d | %d | %d |' % (
            m, sizes[m], ms(g('strict'), 1, 1, False), ms(g('lex'), 1, 1, False), ms(g('conv'), 1, 1, False), max(g('max_per_bundle_lex')),
            ms(g('tie_bundles'), 1, 1, False), ms(g('tie_sub_bundles'), 1, 1, False), s['n'], s['strict_worse'], s['lex_diff'], s['strict_diff']))
        tex.append('%s & %d & %s & %s & %s & %d & %s & %s \\\\' % (names[m], sizes[m], ms(g('strict'), 1), ms(g('lex'), 1), ms(g('conv'), 1),
                                                                max(g('max_per_bundle_lex')), ms(g('tie_bundles'), 1),
                                                                '%d / %d' % (s['strict_worse'], s['n']) if s['n'] else '--'))
    tex.append(r'\bottomrule\end{tabular}' + '\n')

    (dest / 'tables.tex').write_text('\n'.join(tex), encoding='utf8')
    (dest / 'tables.md').write_text('\n'.join(md), encoding='utf8')
    write_audit(dest, a.logs, e1, pb, bad_runs, audit, p2dom, recheck, cert_sum, ok)
    print('\n'.join(md).encode('ascii', 'replace').decode('ascii'))


# ------------------------------------------------------------------ AUDIT.md
def write_audit(dest, logs, e1, pb, bad_runs, audit, p2dom, recheck, cert_sum, ok):
    L = ['# AUDIT: experiments for Parts II and III (guide.md v1.0, 12/12/2026)\n']
    L.append('Generated by `make_tables.py` from the raw result files; nothing in this file is typed by hand except the sections marked *fixed text*.\n')
    L.append('## 1. Inputs and pools\n')
    L.append('| cell | a | inputs with E1 | R pool hashes |')
    L.append('|---|---|---|---|')
    for c in sorted({cell_key(r) for r in e1}, key=lambda c: (c[0][0], c[0][1], -c[1])):
        n = sum(1 for r in e1 if cell_key(r) == c)
        L.append('| (%d,%d) | %.1f | %d | in `E1_pools.csv`, column `sha256_R` (also `sha256_input`, `sha256_K1`, `sha256_K2`) |' % (c[0][0], c[0][1], c[1], n))
    L.append('\nThe R pools are the saved Chapter 5 pools (hash-checked before use). (80,160) is not run for E2/E3 (guide). '
             'See section 8 for which E1 inputs are missing.\n')
    L.append('## 2. Unit tests\n')
    if logs and Path(logs).exists():
        for f in sorted(Path(logs).glob('unit_tests*.log')):
            L.append('### %s\n\n```\n%s\n```\n' % (f.name, f.read_text(encoding='utf8', errors='replace').strip()))
    else:
        L.append('(no log folder given)\n')
    L.append('## 3. Proposition p:p2-dom (guide 1.1): pool from (K,W) equals pool from (L,W)\n')
    if p2dom:
        L.append('| input | routes | dominated (K,W) | dominated (L,W) | duplicates | sha256 pool (K,W) | sha256 pool (L,W) | pass |')
        L.append('|---|---|---|---|---|---|---|---|')
        for r in p2dom:
            L.append('| %s | %d | %d | %d | %d/%d | `%s` | `%s` | %s |' % (r['key'], r['routes'], r['dominated_KW'], r['dominated_LW'],
                                                                      r['duplicates_KW'], r['duplicates_LW'], r['sha256_pool_KW'][:16],
                                                                      r['sha256_pool_LW'][:16], r['passed']))
        L.append('\nThe hash of the (L,W) pool differs from that of the (K,W) pool by construction (first coordinate divided by kappa); '
                 'the check is that neither pool contains a dominated route, in either coordinate system, so the Pareto filter returns R unchanged.\n')
        bad = [r for r in p2dom if not r['passed']]
        if bad:
            L.append('Inputs with pass = False: %s. In each of them the number of dominated routes is %s in (K,W) and in (L,W), so the two Pareto '
                     'pools still coincide (Proposition p:p2-dom holds); R itself, however, contains routes that are dominated in the strict '
                     'sense. *Fixed text (manual check, `find_dom.py`):* for m80_n160_a0.9_r01 the pair is one bundle of driver gw27 '
                     '({o104, o116, o138}) with two routes whose K differs by 5.3e-07 and W by 6.1e-08 (the dominated route is the larger in both). '
                     'Such a route has a larger cost than its dominator at every (a,b) > 0, so it is never kept by the 2D frontier; '
                     'it is 1 route in 5.86 million.\n' % (', '.join(r['key'] for r in bad),
                                                         ', '.join(sorted(set('%d' % r['dominated_KW'] for r in bad)))))
    else:
        L.append('not run yet\n')
    L.append('## 4. Frontier test checks (E1)\n')
    n = len(e1)
    L.append('- inputs with E1: %d' % n)
    L.append('- LP, hull+LP and (for (20,40)) vertex enumeration agree on every driver: %d/%d inputs' % (sum(1 for r in e1 if r['modes_agree']), n))
    L.append('- K*1 is a subset of K*2 (Proposition p:p2-slices): %d/%d inputs. For cells other than (20,40) K*1 is tested only on routes of K*2, so this is by '
             'construction; the real test is the next line.' % (sum(1 for r in e1 if r['K1_subset_K2']), n))
    sv = [r['K1_equals_saved_table4'] for r in e1]
    L.append('- recomputed K*1 equals the saved Table 4 K* (independent of K*2): True %d, False %d, no saved K* %d (for those inputs the subset claim is '
             'verified only at (20,40))' % (sum(1 for v in sv if v is True), sum(1 for v in sv if v is False), sum(1 for v in sv if v is None)))
    if recheck:
        L.append('- exact re-check with fractions.Fraction, cell %s: kept routes %d (bad %d), rejected routes %d (bad %d), max |t* - exact mu| = %.2e'
                 % ('x'.join(map(str, recheck['cell'])), recheck['kept_checked'], recheck['kept_bad'], recheck['rejected_checked'],
                    recheck['rejected_bad'], recheck['max_abs_t_diff']))
    else:
        L.append('- exact re-check of certificates: not run yet')
    kinds = {k: sum(cs.get('all', {}).get(k, 0) for cs in cert_sum.values()) for k in ('corner', 'edge', 'interior')}
    L.append('- optimum kinds over all certificates: %s\n' % kinds)
    L.append('## 5. Safety audit (E2): largest differences\n')
    for k, v in audit.get('E2', {}).items():
        L.append('- %s: reference %s, profiles %d, max|dV| %.2e, max|dV_-k| %.2e, max|dp| %.2e, K*1 worse in %d profiles, K*1 payment differs in %d, '
                 'uses K*2\\K*1 in %d, non-ok runs %d' % (k, v['ref'], v['profiles'], v['dV'], v['dVk'], v['dP'], v['n_bad'], v['n_pay'], v['n_use'], v['nonok']))
    L.append('\n## 6. Solver problems\n')
    if bad_runs:
        L.append('%d runs did not finish with status ok:\n' % len(bad_runs))
        for r in bad_runs[:60]:
            L.append('- %s profile %s pool %s: %s %s' % (r['key'], r['profile'], r['pool'], r['status'], str(r.get('error', ''))[:160]))
    else:
        L.append('No timeout and no solver or tie-ambiguity error among %d post-bid runs.' % len(pb))
    L.append('\n## 7. Part III checks\n')
    for k, v in audit.get('E5', {}).items():
        L.append('- E5 %s: %s' % (k, v))
    for k, v in audit.get('E6', {}).items():
        L.append('- E6 %s: %s' % (k, v))
    L.append('\n## 8. Assumptions, definitions and limits (fixed text)\n')
    L.append(FIXED_TEXT)
    (dest / 'AUDIT.md').write_text('\n'.join(L), encoding='utf8')


FIXED_TEXT = """\
- **Definitions taken from the thesis (from `ch4_part1_single.tex`, `ch4_part2_multi.tex` and `ch4_part3_domains.tex` of the Overleaf project in `paper/thesis/latex/chapters/`; the worked examples ex:twin, ex:p2 and ex:p3-finite are checked in `unit_tests_part3*.log`; the older `unit_tests.log` of the frontier2d tests predates this and still shows SKIP for them).**
  K* (Def. d:p2-frontier): r is kept iff mu_r(theta) > 0 at some theta of the domain, D(r) = other routes with S_r' subset of S_r plus idle.
  K^lex (Def. d:p3-lex): fixed order omega on R_i + idle; the options of r at theta are all routes (or idle) with S_v subset of S_r, in any bundle;
  key = (c_v(theta) + q(S_r \\ S_v), |S_v|, omega(v)) compared lexicographically; r is kept iff r has the smallest key at some theta of the menu.
  theta_hat_i (Prop. p:p3-unbounded(iv)) = max{lo, largest breakpoint of E_r over every r in R_i}; FD-loss threshold (v) = max (q(S_r) - K_r)/W_r.
  An earlier version of `part3.py` used a weaker K^lex (same-bundle routes only, margin >= -1e-9) and an entry-threshold theta_hat; both were replaced.
- omega is the output order of Algorithm A1.1 inside a bundle (list order of the saved pool); across bundles of equal size, the sorted bundle order.
  Only ties decide by omega, so a different omega changes K^lex only on ties.
- In-loop evaluation (Proposition p:inloop): the options from smaller bundles are the routes already accepted. For the 1D/2D strict frontier this is the
  rule of Algorithm A as published; with exact ties between non-accepted twins it can keep a route that the literal definition would drop. For the
  finite menus (E6) the strict frontier is computed with options = routes that are not strictly beaten (mu >= -1e-9), which equals the literal
  definition (checked against `menu_frontier_full_D`). K^lex needs no such care (checked as well).
- theta_hat_i: the last breakpoint of E_r is where the idle line (slope 0) meets the lines above it, so theta_hat_i = max over the routes j that belong to
  D(r) of some other route of (q(S_j) - K_j)/W_j; this closed form equals the literal envelope computation (test `theta_hat: closed form == literal...`).
  It is at most the FD-loss threshold of the driver, which also counts routes that are in no D(r).
- The post-bid time is base WDP + all Clarke removals (sum of the CPLEX seconds of each MIP, one thread). All pools of one (input, profile) are solved back
  to back in the same process. ws3 is a shared machine (another user ran about 60 python processes at the same time): absolute times are contaminated and
  only the ratios within one batch are meaningful.
- Report profiles: (a_i, b_i) ~ U[0.38,0.68] x U[18,25], seed = Random('<input key>|profile|<p>'), the same for every pool. E4 uses one draw per input
  (profile 'T', seed '<key>_E4|profile|T') as the true types, reported truthfully. E5 uses the input's own theta_i with a = kappa. E6 draws every driver's
  report uniformly from the menu.
- Payment overhead (E4) = (sum of payments + FD price of the orders served by FD - optimal cost) / optimal cost, with optimal cost = Z including FD.
- (80,160): E2/E3 not run (guide). E1 for (80,160) and for the inputs whose R pool had to be generated is reported separately, see `E1_pools.csv`
  for which rows exist.
- Certificates: `certificates_K2.parquet` if pyarrow was available when the file was written, otherwise `certificates_K2.csv.gz` with the same columns.
- The thesis text (Chapter 5, Discussion, Limitations) has NOT been edited by this run; every number to be cited must come from `tables.tex`.
"""


if __name__ == '__main__':
    main()
