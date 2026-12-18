"""Audit paired binary alert rules using counts, with exact decision boundaries.

No outcomes on common negatives are needed. The reported error is the fraction
of alerts that were wrong (false discovery proportion), not the fraction of true
negatives that were flagged. An alert is a positive prediction.
"""
from fractions import Fraction as Q
from functools import lru_cache
from math import comb, floor, ceil
from typing import NamedTuple
from .core import hyper_interval


class Corridor(NamedTuple):
    m: int
    lo: int
    hi: int
    direction: int  # 1 = B looks better on alerts, -1 = A looks better on alerts

    def decision(self, low, high):
        if not 0 <= low <= high <= self.m:
            raise ValueError("invalid interval for the new positive count")
        if self.lo > self.hi or high < self.lo or low > self.hi:
            return 0
        if self.lo <= low and high <= self.hi:
            return self.direction
        return None

    def exact(self, n, j):
        if not 0 <= j <= n <= self.m:
            raise ValueError("require 0 <= hits <= reviewed <= new alerts")
        return self.decision(j, j+self.m-n)


class Alerts(NamedTuple):
    n: int  # number of cases including common negatives
    a: int  # old alerts
    b: int  # new system's alerts
    t: int  # true old alerts
    h: int  # true old alerts also flagged by B
    m: int  # alerts issued by B alone

    def validate(self):
        if not all(type(v) is int for v in self):
            raise ValueError("alert counts must be integers")
        if min(self.a,self.b)<=0 or not 0<=self.m<=self.b or self.a+self.m>self.n:
            raise ValueError("impossible coverage or no alerts")
        shared = self.b-self.m
        if not (0<=self.h<=shared and 0<=self.t-self.h<=self.a-shared):
            raise ValueError("inconsistent overlap or hit counts")
        return self

    def gaps(self, k, fp=Q(1), fn=Q(1)):
        self.validate()
        if not 0<=k<=self.m:
            raise ValueError("new hit count out of range")
        f = (Q(fp)*(self.b-self.a)-(Q(fp)+Q(fn))*(self.h+k-self.t))/self.n
        r = Q(self.t,self.a)-Q(self.h+k,self.b)
        return f,r

    def corridor(self, eps=Q(1,200), eps_r=None, fp=Q(1), fn=Q(1)):
        self.validate()
        eps = Q(eps)
        eps_r = eps if eps_r is None else Q(eps_r)
        fp,fn = Q(fp),Q(fn)
        if fp<=0 or fn<=0 or eps<0 or not 0<=eps_r<1:
            raise ValueError("require positive costs and valid nonnegative margins")
        f = self.t-self.h+fp*(self.b-self.a)/(fp+fn)
        r = Q(self.b*self.t,self.a)-self.h
        ef = self.n*eps/(fp+fn)
        er = self.b*eps_r
        if f>=r:
            left,right,sign = r+er,f-ef,1
        else:
            left,right,sign = f+ef,r-er,-1
        lo,hi = max(0,floor(left)+1),min(self.m,ceil(right)-1)
        return Corridor(self.m,lo,hi,sign if lo<=hi else 0)


def counts_from_rows(rows):
    """Unflagged answers may be blank. Here truth 1 means a genuine positive."""
    ids = set()
    a = b = t = h = 0
    new = []
    for uid,ga,gb,truth in rows:
        if not uid or uid in ids or ga not in (0,1) or gb not in (0,1):
            raise ValueError("duplicate/missing ID or invalid gate")
        ids.add(uid)
        if truth not in ("","0","1") or (ga and not truth):
            raise ValueError("every old alert requires a verified 0/1 label")
        if not ga and truth:
            raise ValueError("use ordered follow-up for new labels, keep the baseline file frozen")
        a += ga
        b += gb
        t += int(ga and truth=="1")
        h += int(ga and gb and truth=="1")
        if not ga and gb:
            new.append(uid)
    return Alerts(len(ids),a,b,t,h,len(new)).validate(),new


def advance(paths):
    return [a+b for a,b in zip(paths+[0],[0]+paths)]


def ways(n,k):
    return comb(n,k) if 0<=k<=n else 0


@lru_cache(maxsize=512)
def left_tail(m,total,risk):
    """First passage J_n <= boundary[n] under total successes >= total.

    At n<m spend at most n/m of the assigned risk cumulatively. Charge full
    completions of paths that cross for the first time. Use exact integers.
    At census reject exactly for J_m < total.
    """
    if m<=0 or not 0<=total<=m or not 0<risk<1:
        raise ValueError("invalid boundary inputs")
    denom = comb(m,total)
    cut = [-1]
    paths,spent = [1],0
    for n in range(1,m):
        paths = advance(paths)
        max_cross = (n*denom*risk.numerator)//(m*risk.denominator)
        j = 0
        while j<=n:
            c = paths[j]*ways(m-n,total-j)
            if spent+c > max_cross:
                break
            spent += c
            paths[j] = 0
            j += 1
        cut.append(j-1)
    return tuple(cut+[total-1])


class Sequential:
    """A two-sided interval-membership decision, not a confidence interval.

    Uniform random order without replacement. Do not change the batch, costs,
    margin or audit method after revealing outcomes. Return at the first stop.
    """
    def __init__(self, cor, risk=Q(1,20)):
        self.cor, self.risk = cor, Q(risk)
        if not 0<self.risk<1:
            raise ValueError("risk outside (0,1)")
        if cor.exact(0,0) is not None:
            return
        m,l,u,_ = cor
        sides = int(l>0)+int(u<m)
        never = (-1,)*(m+1)
        self.low_out = left_tail(m,l,self.risk/sides) if l else never
        self.high_out = left_tail(m,m-u,self.risk/sides) if u<m else never
        self.low_in = left_tail(m,m-l+1,self.risk) if l else None
        self.high_in = left_tail(m,u+1,self.risk) if u<m else None

    def at(self,n,j):
        hard = self.cor.exact(n,j)
        if hard is not None:
            return hard
        if j<=self.low_out[n] or n-j<=self.high_out[n]:
            return 0
        if ((self.low_in is None or n-j<=self.low_in[n]) and
            (self.high_in is None or j<=self.high_in[n])):
            return self.cor.direction
        return None


def separate(alerts, low, high, margin=Q(1,200)):
    """Strong baseline using both exact marginal ranges but independent choices."""
    fl,rl = alerts.gaps(high)
    fh,rh = alerts.gaps(low)
    if fl>margin and rh<-margin:
        return 1
    if fh<-margin and rl>margin:
        return -1
    if (fh>margin and rl<-margin) or (fl<-margin and rh>margin):
        return None
    return 0


def evaluate(cor, total, kind, risk=Q(1,20), alerts=None, margin=Q(1,200)):
    """Exhaustively count completed 0/1 strings, grouped by first stopping prefix."""
    if not 0<=total<=cor.m:
        raise ValueError("total outside population")
    m = cor.m
    truth = cor.exact(m,total)
    if kind == "exact":
        fn = cor.exact
    elif kind == "anytime":
        def fn(n,j):
            return cor.decision(*hyper_interval(m,n,j,risk))
    elif kind == "separate" or kind == "sep_any":
        if alerts is None or alerts.corridor(margin)!=cor:
            raise ValueError("need the matching alert table")
        def fn(n,j):
            low,high = (j,j+m-n) if kind=="separate" else hyper_interval(m,n,j,risk)
            return separate(alerts,low,high,margin)
    elif kind == "target":
        fn = Sequential(cor,risk).at
    else:
        raise ValueError("unknown stopping rule")
    denom = comb(m,total)
    paths = [1]
    cost = wrong = finished = 0
    for n in range(m+1):
        if n:
            paths = advance(paths)
        for j in range(max(0,n-m+total),min(n,total)+1):
            if not paths[j]:
                continue
            result = fn(n,j)
            if result is None:
                continue
            c = paths[j]*comb(m-n,total-j)
            cost += n*c
            wrong += int(result!=truth)*c
            finished += c
            paths[j] = 0
        if finished == denom:
            break
    if finished!=denom or Q(wrong,denom) > (0 if kind in ("exact","separate") else risk):
        raise AssertionError("invalid census or risk excess")
    return Q(cost,denom), Q(wrong,denom)
