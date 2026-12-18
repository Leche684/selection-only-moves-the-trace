"""Integer certificates for a pair of selective classifiers. Standard library only.

F = full error(B) - full error(A). R = reported error(B) - reported error(A).
Use correctness indicators, so the numerators count A correct minus B correct.
All comparisons at the decision boundary use integers or fractions.
"""
from fractions import Fraction
from functools import lru_cache
from itertools import product
from math import comb
from typing import NamedTuple


class Row(NamedTuple):
    id: str
    a: str
    b: str
    ga: int
    gb: int
    truth: str = ""

    @property
    def key(self):
        return ("E" if self.a == self.b else "D") + str(self.ga) + str(self.gb)

    def category(self):
        """E: joint hit, miss. D: A hit, B hit, other."""
        if not self.truth:
            raise ValueError("missing outcome")
        if self.a == self.b:
            return int(self.truth != self.a)
        return 0 if self.truth == self.a else 1 if self.truth == self.b else 2


class Base(NamedTuple):
    n: int
    na: int
    nb: int
    f: int
    r: int

    @property
    def scale(self):
        return self.na * self.nb


def split(rows, binary=False):
    """Known terms and groups of unknown labels. Any mask is permitted."""
    n, na, nb = len(rows), sum(x.ga for x in rows), sum(x.gb for x in rows)
    if not n or not na or not nb:
        raise ValueError("each system must release at least one prediction")
    groups, seen = {}, set()
    f = r = 0
    labels = set()
    for row in rows:
        if not row.id or row.id in seen or not row.a or not row.b:
            raise ValueError("row ID must be unique and both provisional answers must exist")
        if row.ga not in (0, 1) or row.gb not in (0, 1):
            raise ValueError("gate must be 0 or 1")
        seen.add(row.id)
        if binary:
            labels.update((row.a, row.b))
            if row.truth:
                labels.add(row.truth)
        if row.truth:
            x, y = int(row.a == row.truth), int(row.b == row.truth)
            f += x - y
            r += row.ga * nb * x - row.gb * na * y
        elif row.a != row.b or row.ga * nb != row.gb * na:
            groups.setdefault(row.key, []).append(row)
    if binary and len(labels) > 2:
        raise ValueError("binary mode requires one common two-label alphabet")
    return Base(n, na, nb, f, r), groups


class Box(NamedTuple):
    """Integer category totals, jointly constrained to sum to m."""
    m: int
    lo: tuple
    hi: tuple


def tighten(m, lo, hi):
    if (m < 0 or len(lo) != len(hi) or any(x < 0 or x > y or y > m
        for x, y in zip(lo, hi)) or sum(lo) > m or sum(hi) < m):
        raise ValueError("empty count region")
    sl, sh = sum(lo), sum(hi)
    return Box(m, tuple(max(x, m-sh+y) for x, y in zip(lo, hi)),
               tuple(min(y, m-sl+x) for x, y in zip(lo, hi)))


def free_box(key, m, binary=False):
    if key[0] == "E":
        return Box(m, (0, 0), (m, m))
    return Box(m, (0, 0, 0), (m, m, 0 if binary else m))


def optimize(box, weights):
    """Minimize a linear form over a bounded integer composition."""
    remain = box.m-sum(box.lo)
    total = sum(t*w for t, w in zip(box.lo, weights))
    for i in sorted(range(len(weights)), key=weights.__getitem__):
        take = min(remain, box.hi[i]-box.lo[i])
        remain -= take
        total += take*weights[i]
    if remain:
        raise ValueError("empty count region")
    return total


def coeff(base, key):
    a, b = int(key[1])*base.nb, int(key[2])*base.na
    if key[0] == "E":
        return (0, 0), (a-b, 0)
    return (1, -1, 0), (a, -b, 0)


def ranges(base, boxes):
    """Exact marginal extrema over the supplied composition sets."""
    low = [base.f, base.r, base.f*base.scale-base.r*base.n]
    high = low[:]
    for key, box in boxes.items():
        u, v = coeff(base, key)
        w = tuple(i*base.scale-j*base.n for i, j in zip(u, v))
        for i, weights in enumerate((u, v, w)):
            low[i] += optimize(box, weights)
            high[i] -= optimize(box, tuple(-c for c in weights))
    return tuple(zip(low, high))


def _parity_costs(box, a, b):
    """Min reported numerator at fixed full numerator, in step-two sequences.

    z is #A-only minus #B-only. For fixed z choose #B at an endpoint.
    Break the sequences into runs of equal incremental costs.
    """
    l, u, m = box.lo, box.hi, box.m
    runs = [[], []]
    first = [None, None]
    last = [None, None]
    for z in range(-m, m+1):
        low = max(l[1], l[0]-z, (m-u[2]-z+1)//2)
        high = min(u[1], u[0]-z, (m-l[2]-z)//2)
        if low > high:
            continue
        cost = a*z+(a-b)*(low if a >= b else high)
        j = z % 2
        if last[j] is None:
            first[j] = z, cost
        else:
            zz, cc = last[j]
            step = cost-cc
            if zz+2 != z or step < 0 or (runs[j] and step < runs[j][-1][0]):
                raise ArithmeticError("nonconvex or disconnected parity class")
            if runs[j] and runs[j][-1][0] == step:
                runs[j][-1][1] += 1
            else:
                runs[j].append([step, 1])
        last[j] = z, cost
    return [(start[0], start[1], runs[i]) for i, start in enumerate(first) if start is not None]


def min_reported(base, boxes, sign, needed):
    """Min sign*R numerator subject to sign*F numerator >= needed.

    Return None if infeasible. Flipping sign exchanges baseline and candidate.
    Handles any mask, including missing labels on releases of both systems.
    """
    fixed = sign*base.r
    choices = []
    for key, box in boxes.items():
        a, b = int(key[1])*base.nb, int(key[2])*base.na
        if key[0] == "E":
            fixed += optimize(box, (sign*(a-b), 0))
        else:
            if sign == -1:
                a, b = b, a
                box = Box(box.m, (box.lo[1], box.lo[0], box.lo[2]),
                          (box.hi[1], box.hi[0], box.hi[2]))
            choices.append(_parity_costs(box, a, b))
    best = None
    for parts in product(*choices):
        start = sign*base.f+sum(p[0] for p in parts)
        cost = fixed+sum(p[1] for p in parts)
        left = max(0, (needed-start+1)//2)
        for delta, count in sorted(run for p in parts for run in p[2]):
            size = min(left, count)
            cost += size*delta
            left -= size
            if not left:
                break
        if not left and (best is None or cost < best):
            best = cost
    return best


def _legacy(base, boxes, sign, needed):
    """Constant-time specialization when every A release has a label."""
    eq = boxes.get("E01", free_box("E01", 0))
    new = boxes.get("D01", free_box("D01", 0))
    hidden = boxes.get("D00", free_box("D00", 0))
    l, u, m = new.lo, new.hi, new.m
    if sign == 1:
        # Maximize the B hits j under F >= needed.
        need = needed-base.f+optimize(hidden, (-1, 1, 0))
        j = min(u[1], u[0]-need, (m-l[2]-need)//2)
        if j < l[1]:
            return None
        return base.r-base.na*(eq.hi[0]+j)
    # Minimize j under F <= -needed.
    cap = -needed-base.f-optimize(hidden, (1, -1, 0))
    j = max(l[1], l[0]-cap, (m-u[2]-cap+1)//2)
    if j > u[1]:
        return None
    return -base.r+base.na*(eq.lo[0]+j)


class Verdict(NamedTuple):
    bounds: tuple
    possible: tuple
    required: tuple
    rectangle: tuple

    @property
    def decision(self):
        if self.required[0]:
            return "B looks better on reports but is worse on the full batch"
        if self.required[1]:
            return "A looks better on reports but is worse on the full batch"
        if not any(self.possible):
            return "reversal excluded at this margin"
        return "unresolved"


def verdict(base, boxes, margin=Fraction(1, 100)):
    """Strict margin on both axes. 'Required' means forced in that orientation."""
    if not isinstance(margin, Fraction):
        margin = Fraction(str(margin))
    if margin < 0 or margin >= 1:
        raise ValueError("use a margin in [0,1)")
    nf = int(margin*base.n)+1
    nr = int(margin*base.scale)+1
    intervals = ranges(base, boxes)
    (fl, fh), (rl, rh), _ = intervals
    forced = (fl >= nf and rh <= -nr, fh <= -nf and rl >= nr)
    rectangle = (fh >= nf and rl <= -nr, fl <= -nf and rh >= nr)
    method = _legacy if boxes.keys() <= {"D00", "D01", "E01"} else min_reported
    possible = []
    for sign, ok in zip((1, -1), rectangle):
        opt = method(base, boxes, sign, nf) if ok else None
        possible.append(opt is not None and opt <= -nr)
    return Verdict(intervals, tuple(possible), forced, rectangle)


def scale_ranges(base, result):
    return [[float(Fraction(x, s)) for x in row] for row, s in zip(
        result.bounds, (base.n, base.scale, base.n*base.scale))]


def widths(base, key, binary=False):
    box = free_box(key, 1, binary)
    return tuple(hi-lo for lo, hi in ranges(base, {key: box}))


def legacy_schedule(base, sizes):
    """An order minimizing max(width F, width R) at every initial-approval budget."""
    if not sizes.keys() <= {"D00", "D01", "E01"}:
        raise ValueError("the legacy order requires all A releases labeled")
    d, h, e = (sizes.get(k, 0) for k in ("D01", "D00", "E01"))
    seq = ["D01"]*d
    while e or h:
        if 2*h*base.nb >= e*base.n:
            seq.append("D00")
            h -= 1
        else:
            seq.append("E01")
            e -= 1
    return seq


def allocation(base, sizes, budget, binary=False, target="joint"):
    """Minimax marginal widths for any label mask and a fixed budget."""
    if budget < 0:
        raise ValueError("negative budget")
    budget = min(budget, sum(sizes.values()))
    ww = {k: widths(base, k, binary) for k in sizes}
    def take(keys, k):
        out = {}
        for key in keys:
            out[key] = min(k, sizes[key])
            k -= out[key]
        return out
    if target in ("full", "reported", "distortion"):
        i = ("full", "reported", "distortion").index(target)
        return take(sorted((k for k in sizes if ww[k][i]), key=lambda k: (-ww[k][i], k)), budget)
    if target != "joint":
        raise ValueError("unknown objective")
    ds = sorted((k for k in sizes if k[0] == 'D'), key=lambda k: (-ww[k][1], k))
    es = sorted((k for k in sizes if k[0] == 'E'), key=lambda k: (-ww[k][1], k))
    best, plan = None, {}
    for j in range(max(0, budget-sum(sizes[k] for k in es)), min(budget, sum(sizes[k] for k in ds))+1):
        ct = dict(take(ds, j), **take(es, budget-j))
        f, r = [sum((sizes[k]-ct[k])*ww[k][i] for k in sizes) for i in (0, 1)]
        obj = (max(f*base.scale, r*base.n), f*base.scale+r*base.n)
        if best is None or obj < best:
            best, plan = obj, ct
    return plan


@lru_cache(maxsize=65536)
def hyper_interval(m, n, k, alpha):
    """Inverted uniform-prior hypergeometric likelihood ratio, closed endpoints.

    Retain K if C(K,k) C(m-K,n-k) (n+1) >= alpha C(m,n).
    Never approximate a likelihood or a threshold with floating point.
    """
    if not 0 <= k <= n <= m or not 0 < alpha < 1 or not isinstance(alpha, Fraction):
        raise ValueError("invalid sample counts or rational alpha")
    if n == 0 or n == m:
        return k, m-n+k
    L, R = k, m-n+k
    need = alpha.numerator*comb(m, n)
    factor = (n+1)*alpha.denominator
    def ok(t):
        return comb(t, k)*comb(m-t, n-k)*factor >= need
    # Ratio L(K+1)/L(K) >= 1 iff n*(K+1) <= k*(m+1).
    mid = max(L, min(R, k*(m+1)//n))
    if not ok(mid):
        raise ArithmeticError("no mode")
    lo, hi = L, mid
    while lo < hi:
        j = (lo+hi)//2
        if ok(j):
            hi = j
        else:
            lo = j+1
    lower = lo
    lo, hi = mid, R
    while lo < hi:
        j = (lo+hi+1)//2
        if ok(j):
            lo = j
        else:
            hi = j-1
    return lower, hi


def tests_used(sizes, binary=False):
    return sum(1 if key[0] == "E" or binary else 3 for key, m in sizes.items() if m)


def confidence_box(key, m, counts, alpha_each, binary=False):
    """Intersect simultaneous category intervals with the known integer simplex."""
    if any(v < 0 for v in counts) or sum(counts) > m:
        raise ValueError("bad counts")
    if key[0] == "E" or binary:
        if key[0] == "D" and counts[2]:
            raise ValueError("binary disagreements cannot both miss")
        l, h = hyper_interval(m, sum(counts), counts[0], alpha_each)
        tail = () if key[0] == "E" else (0,)
        return Box(m, (l, m-h)+tail, (h, m-l)+tail)
    iv = [hyper_interval(m, sum(counts), k, alpha_each) for k in counts]
    return tighten(m, [x[0] for x in iv], [x[1] for x in iv])


def confidence_region(sizes, counts, alpha=Fraction(1, 20), binary=False):
    if not sizes:
        return {}
    if not isinstance(alpha, Fraction) or not (0 < alpha < 1):
        raise ValueError("risk must be a fraction strictly between 0 and 1")
    each = alpha/max(1, tests_used(sizes, binary))
    return {k: confidence_box(k, m, counts[k], each, binary) for k, m in sizes.items()}


def full_region(sizes, binary=False):
    return {k: free_box(k, n, binary) for k, n in sizes.items()}


def summary(base, result):
    return dict(status=result.decision, possible=list(result.possible),
                forced=list(result.required), separate_bounds_possible=list(result.rectangle),
                scaled_endpoints=list(result.bounds),
                denominators=[base.n, base.scale, base.n*base.scale],
                approximate_intervals=dict(zip(("full", "reported", "full_minus_reported"),
                                               scale_ranges(base, result))))
