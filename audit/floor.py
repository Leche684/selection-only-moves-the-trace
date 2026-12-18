"""Smallest label set proving every reversal verdict on a *completed* batch.

Every membership mask must be an interval in the supplied ordering of
candidates. This holds for two nested chains listed in opposite directions.
This retrospective bound uses the actual gold totals. Never use it to decide
which as-yet unknown outcome to inspect next.
"""
from collections import Counter


def demands(c,k):
    if type(k) is not int or k<0 or k>c.m:
        raise ValueError("invalid number of positives")
    if c.exact(0,0) is not None:
        return 0,0
    if k<c.lo:
        return c.m-c.lo+1,0
    if k>c.hi:
        return 0,c.hi+1
    return c.m-c.hi,c.lo


def maximum_path(need,pairs):
    """Maximal sum of demands less adjacent same-label intersections."""
    n = len(need)
    values,back = [],[]
    for j in range(n):
        value,i = max([(0,-1)]+[(values[k]-pairs[k][j],k) for k in range(j)])
        values.append(value+need[j])
        back.append(i)
    score,i = max([(0,-1)]+[(v,i) for i,v in enumerate(values)])
    path = []
    while i>=0:
        path.append(i)
        i = back[i]
    return score,path[::-1]


def cover(need,intervals):
    """Primal longest-endpoint cover and independent dual path."""
    n = len(need)
    pairs = [[0]*n for _ in range(n)]
    for (l,h),count in intervals.items():
        if not 0<=l<=h<n or type(count) is not int or count<0:
            raise ValueError("invalid interval counts")
        for i in range(l,h+1):
            for j in range(i,h+1):
                pairs[i][j] += count
    floor,path = maximum_path(need,pairs)
    left = intervals.copy()
    used = Counter()
    for j,d in enumerate(need):
        if type(d) is not int or not 0<=d<=pairs[j][j]:
            raise ValueError("infeasible demands")
        short = d-sum(v for (l,r),v in used.items() if l<=j<=r)
        for row in sorted(left,key=lambda t:-t[1]):
            if short<=0:
                break
            if row[0]<=j<=row[1]:
                cnt = min(left[row],short)
                left[row] -= cnt
                used[row] += cnt
                short -= cnt
        if short>0:
            raise ArithmeticError("coverage failure")
    if sum(used.values())!=floor:
        raise ArithmeticError("primal/dual mismatch")
    return floor,path,used


def minimum(corridors,pattern_counts,permutation):
    n = len(corridors)
    if sorted(permutation)!=list(range(n)):
        raise ValueError("need a permutation of candidate indices")
    ms,ks = [0]*n,[0]*n
    choices = [Counter(),Counter()]
    for mask,m,k in pattern_counts:
        if (type(mask) is not int or not 0<mask<(1<<n) or type(m) is not int or
            type(k) is not int or not 0<=k<=m):
            raise ValueError("invalid pattern")
        selected = [p for p,i in enumerate(permutation) if mask&(1<<i)]
        l,r = min(selected),max(selected)
        if r-l+1!=len(selected):
            raise ValueError("the supplied order does not give consecutive memberships")
        for j in selected:
            ms[j] += m
            ks[j] += k
        choices[0][l,r] += m-k
        choices[1][l,r] += k
    if ms!=[corridors[i].m for i in permutation]:
        raise ValueError("counts disagree with candidate lists")
    need = [demands(corridors[i],ks[j]) for j,i in enumerate(permutation)]
    return [cover([row[label] for row in need],choices[label])[:2] for label in (0,1)]
