"""Part II: two-dimensional frontier test (Algorithm A2) for a driver whose private type is (a, b) in A x B.

Route cost at report (a, b):  a * L + b * W,  L = K / kappa  (extra km), W = time (h).
A route r of bundle S is KEPT when its margin is positive for some report in the box,

    mu_r(a, b) = min over r' in D(r) of  [ a L' + b W' + q(S \\ S') ]  -  [ a L + b W ],

where D(r) holds the empty route (everything to FD, q(S)), the routes of proper sub-bundles S' (rest of S to FD) and
the other routes of the same bundle. mu_r is concave and piecewise linear, so  max mu_r  is the LP

    max t   s.t.  t <= a (L'-L) + b (W'-W) + c'   for all r' in D(r),   a in [a_lo,a_hi], b in [b_lo,b_hi].

Three ways to decide, for cross-checking: lp (HiGHS), vertices (enumeration of Lemma "planes"), exact (Fractions at a
given point). The hull prefilter is a necessary condition: r must be the strict minimiser of L + rho W among the routes of
its own bundle for some rho = b/a in [b_lo/a_hi, b_hi/a_lo].

Pure functions; numpy + scipy only. A pool is {bundle (frozenset): [(K, W), ...]} for ONE driver.
"""
import itertools
import time
from fractions import Fraction

import numpy as np
from scipy.optimize import linprog

EPS_FR = 1e-9          # same margin threshold as hica.algorithm_a.frontier (tol=1e-9)
KAPPA = 0.45
BOX_I = (0.38, 0.68, 18.0, 25.0)   # a_lo, a_hi, b_lo, b_hi


# ------------------------------------------------------------------ hull prefilter
def hull_candidates(points, rho_lo, rho_hi, slack=1e-12):
    """points: [(L, W)]. Return indices of points that minimise L + rho*W (uniquely) for some rho in [rho_lo, rho_hi].
    Conservative: never rejects a point that is a strict minimiser for a rho in the interval."""
    n = len(points)
    if n <= 1:
        return list(range(n))
    order = sorted(range(n), key=lambda i: (points[i][1], points[i][0]))   # by W, then L
    # lower-left chain: keep points with strictly decreasing L as W increases
    chain = []
    best_L = float('inf')
    for i in order:
        if points[i][0] < best_L - 1e-15:
            chain.append(i)
            best_L = points[i][0]
    # lower convex hull of the chain (L decreasing in W): standard monotone chain on (W, L)
    hull = []
    for i in chain:
        Wi, Li = points[i][1], points[i][0]
        while len(hull) >= 2:
            (Lh1, Wh1), (Lh2, Wh2) = points[hull[-2]], points[hull[-1]]
            cross = (Wh2 - Wh1) * (Li - Lh1) - (Lh2 - Lh1) * (Wi - Wh1)
            if cross <= 0:       # hull[-1] lies on or above the segment hull[-2] -> hull[-1]'s successor
                hull.pop()
            else:
                break
        hull.append(i)
    out = []
    for k, i in enumerate(hull):
        # rho interval where vertex k minimises L + rho W: between the slopes of the adjacent hull edges
        # hull is ordered by increasing W (decreasing L): the previous vertex has smaller W, the next larger W
        lo_r = 0.0
        hi_r = float('inf')
        Li, Wi = points[i]
        if k > 0:
            Lp, Wp = points[hull[k - 1]]
            hi_r = (Lp - Li) / (Wi - Wp)            # i beats the previous vertex only for rho <= this
        if k < len(hull) - 1:
            Ln, Wn = points[hull[k + 1]]
            lo_r = (Li - Ln) / (Wn - Wi)            # i beats the next vertex only for rho >= this
        if hi_r >= rho_lo - slack and lo_r <= rho_hi + slack:
            out.append(i)
    return out


# ------------------------------------------------------------------ planes
def build_planes(r_LW, S, same_bundle, sub_accepted, q):
    """Planes (A, B, C) with f(a,b) = A a + B b + C, one per element of D(r).
    r_LW = (L, W); same_bundle = [(L', W')] other routes of S; sub_accepted = {T: [(L', W')]} accepted sub-bundles."""
    L, W = r_LW
    qS = sum(q[o] for o in S)
    P = [(-L, -W, qS)]                                    # empty route
    for (L2, W2) in same_bundle:
        P.append((L2 - L, W2 - W, 0.0))
    for T, rts in sub_accepted.items():
        qrest = qS - sum(q[o] for o in T)
        for (L2, W2) in rts:
            P.append((L2 - L, W2 - W, qrest))
    return P


def _classify(a, b, box, tol=1e-9):
    a_lo, a_hi, b_lo, b_hi = box
    on_a = abs(a - a_lo) <= tol * max(1.0, abs(a_lo)) or abs(a - a_hi) <= tol * max(1.0, abs(a_hi))
    on_b = abs(b - b_lo) <= tol * max(1.0, abs(b_lo)) or abs(b - b_hi) <= tol * max(1.0, abs(b_hi))
    return 'corner' if (on_a and on_b) else ('edge' if (on_a or on_b) else 'interior')


def mu_at(planes, a, b):
    return min(A * a + B * b + C for (A, B, C) in planes)


def lp_margin(planes, box=BOX_I):
    """max_t of the LP. Returns (t*, a*, b*, kind)."""
    a_lo, a_hi, b_lo, b_hi = box
    n = len(planes)
    M = np.asarray(planes, dtype=float)
    # variables x = (a, b, t); minimise -t; t - A a - B b <= C
    Aub = np.empty((n, 3))
    Aub[:, 0] = -M[:, 0]
    Aub[:, 1] = -M[:, 1]
    Aub[:, 2] = 1.0
    res = linprog([0.0, 0.0, -1.0], A_ub=Aub, b_ub=M[:, 2],
                  bounds=[(a_lo, a_hi), (b_lo, b_hi), (None, None)], method='highs')
    if res.status != 0:
        raise RuntimeError('LP failed: %s' % res.message)
    a, b, t = res.x
    return float(t), float(a), float(b), _classify(a, b, box)


def vertex_margin(planes, box=BOX_I, chunk=20000):
    """max_t by enumerating the candidate points of Lemma 'planes': 4 corners, every pair of planes on each of the 4 edges,
    every triple of planes inside the rectangle. Returns (t*, a*, b*, kind). O(|D|^3); for cross-checks only."""
    a_lo, a_hi, b_lo, b_hi = box
    M = np.asarray(planes, dtype=float)
    A, B, C = M[:, 0], M[:, 1], M[:, 2]
    n = len(M)
    cand = [(a, b) for a in (a_lo, a_hi) for b in (b_lo, b_hi)]
    cand = np.array(cand, dtype=float)
    pts = [cand]
    idx_i, idx_j = np.triu_indices(n, 1)
    dA, dB, dC = A[idx_i] - A[idx_j], B[idx_i] - B[idx_j], C[idx_i] - C[idx_j]
    # f_i = f_j  <=>  dA a + dB b + dC = 0
    for a_fix in (a_lo, a_hi):
        ok = np.abs(dB) > 1e-14
        b = np.where(ok, -(dC + dA * a_fix) / np.where(ok, dB, 1.0), np.nan)
        m = ok & (b >= b_lo - 1e-12) & (b <= b_hi + 1e-12)
        pts.append(np.stack([np.full(m.sum(), a_fix), b[m]], axis=1))
    for b_fix in (b_lo, b_hi):
        ok = np.abs(dA) > 1e-14
        a = np.where(ok, -(dC + dB * b_fix) / np.where(ok, dA, 1.0), np.nan)
        m = ok & (a >= a_lo - 1e-12) & (a <= a_hi + 1e-12)
        pts.append(np.stack([a[m], np.full(m.sum(), b_fix)], axis=1))
    # triples
    for i in range(n):
        j, k = np.triu_indices(n - i - 1, 1)
        j, k = j + i + 1, k + i + 1
        if len(j) == 0:
            continue
        a1, b1, c1 = A[i] - A[j], B[i] - B[j], C[j] - C[i]       # a1 a + b1 b = c1
        a2, b2, c2 = A[i] - A[k], B[i] - B[k], C[k] - C[i]
        det = a1 * b2 - a2 * b1
        ok = np.abs(det) > 1e-14
        det_s = np.where(ok, det, 1.0)
        a = (c1 * b2 - c2 * b1) / det_s
        b = (a1 * c2 - a2 * c1) / det_s
        m = ok & (a >= a_lo - 1e-12) & (a <= a_hi + 1e-12) & (b >= b_lo - 1e-12) & (b <= b_hi + 1e-12)
        if m.any():
            pts.append(np.stack([a[m], b[m]], axis=1))
    P = np.concatenate(pts, axis=0)
    P[:, 0] = np.clip(P[:, 0], a_lo, a_hi)
    P[:, 1] = np.clip(P[:, 1], b_lo, b_hi)
    best, bp = -np.inf, None
    for s in range(0, len(P), chunk):
        blk = P[s:s + chunk]
        vals = (blk[:, 0:1] * A[None, :] + blk[:, 1:2] * B[None, :] + C[None, :]).min(axis=1)
        k = int(np.argmax(vals))
        if vals[k] > best:
            best, bp = float(vals[k]), (float(blk[k, 0]), float(blk[k, 1]))
    return best, bp[0], bp[1], _classify(bp[0], bp[1], box)


def exact_mu(planes, a, b):
    """mu at (a, b) with Fractions (binary64 coefficients taken exactly)."""
    fa, fb = Fraction(a), Fraction(b)
    return min(Fraction(A) * fa + Fraction(B) * fb + Fraction(C) for (A, B, C) in planes)


# ------------------------------------------------------------------ the frontier of one driver
def frontier_driver(pool, q, kappa=KAPPA, box=BOX_I, mode='hull_lp', eps=EPS_FR, full_pool_d=False, certs=None,
                    only=None):
    """Two-dimensional in-loop frontier of one driver (Proposition 'inloop').

    pool: {bundle: [(K, W), ...]}. Bundles are processed by size; routes of smaller bundles enter D(r) only if accepted.
    mode: 'lp' (LP for every route), 'hull_lp' (hull prefilter first), 'vertex' (enumeration instead of LP).
    full_pool_d: if True, D(r) uses ALL routes of the proper sub-bundles (reference definition, no in-loop pruning).
    certs: optional list; receives (bundle, K, W, a*, b*, t*, kind) for every kept route.
    only: optional {bundle: set of (K, W)}: only these routes are tested (the others are rejected without a test). Valid
    when the kept set is known to be a subset of `only` (K*^1 within K*^2, Proposition 'slices'); D(r) still uses all of R.
    Returns (kept pool {bundle: [(K, W)]}, stats dict)."""
    a_lo, a_hi, b_lo, b_hi = box
    rho_lo, rho_hi = b_lo / a_hi, b_hi / a_lo
    st = dict(routes=0, hull_rejected=0, lp_solved=0, kept=0, corner=0, edge=0, interior=0, seconds_hull=0.0,
              seconds_lp=0.0)
    accepted = {}                                   # bundle -> [(L, W)]
    kept = {}
    by_size = sorted(pool, key=lambda S: (len(S), sorted(S)))
    for S in by_size:
        rts = pool[S]
        LW = [(K / kappa, W) for (K, W) in rts]
        n = len(LW)
        st['routes'] += n
        sub = {}
        src = pool if full_pool_d else accepted
        for r in range(1, len(S)):
            for T in itertools.combinations(sorted(S), r):
                T = frozenset(T)
                if T in src and src[T]:
                    sub[T] = [(K / kappa, W) for (K, W) in src[T]] if full_pool_d else src[T]
        if mode in ('hull_lp', 'vertex_hull'):
            t0 = time.perf_counter()
            cand = set(hull_candidates(LW, rho_lo, rho_hi))
            st['seconds_hull'] += time.perf_counter() - t0
            st['hull_rejected'] += n - len(cand)
        else:
            cand = set(range(n))
        acc = []
        allowed = None if only is None else only.get(S, set())
        for i in range(n):
            if i not in cand:
                continue
            if allowed is not None and rts[i] not in allowed:
                continue
            planes = build_planes(LW[i], S, [LW[j] for j in range(n) if j != i], sub, q)
            t0 = time.perf_counter()
            if mode.startswith('vertex'):
                t, a, b, kind = vertex_margin(planes, box)
            else:
                t, a, b, kind = lp_margin(planes, box)
            st['seconds_lp'] += time.perf_counter() - t0
            st['lp_solved'] += 1
            if t > eps:
                acc.append(i)
                st['kept'] += 1
                st[kind] += 1
                if certs is not None:
                    certs.append((S, rts[i][0], rts[i][1], a, b, t, kind))
        if acc:
            kept[S] = [rts[i] for i in acc]
            accepted[S] = [LW[i] for i in acc]
    return kept, st
