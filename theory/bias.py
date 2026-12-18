"""Rational certificate for the full [1/4,3/4] task-prior interval.

The two enclosures of d* come from the original integer-certified calculation.
No floating-point transcendental, posterior grid or rate optimization is used.
"""
import json
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = F(9,40)
RADIUS = F(1,4)


def var(v):
    return v*(1-v)


def check(row):
    c = F(row["c1"])
    ds = [tuple(map(F,row[key])) for key in ("d0","d1")]
    assert c in (0,F(6,25))
    left,right = sorted(ds)
    assert 0<left[0]<=left[1]<right[0]<=right[1]<F(1,2)
    # A lower bound on the logit difference via a convex integral and an upper
    # bound from the secant. All entropic costs below are in nats per date.
    gap = (right[0]-left[1])/var((left[1]+right[1])/2)
    slope_max = (right[1]-left[0])/var(left[0])
    curvature = var(left[0])*gap**2/2
    # A two-point output experiment that preserves the stationary error budget.
    sign = 1 if not c else -1
    u1 = D+sign*F(1,500)
    w = F(1,5)/(F(3,5)-c*u1)
    u0 = D-w*(u1-D)/(1-w)
    assert (1-w)*u0+w*u1==D
    assert w==(1-w)*F(1,5)+w*(F(3,5)+c*u1)
    weights = (1-w,w)
    us = (u0,u1)
    slopes = [F(3,10)/(1-2*u)+F(7,10)/(1-2*D) for u in us]
    r = [F(1,2)-RADIUS*s for s in slopes]
    assert min(r)>0
    js = var(w)*(r[1]-r[0])**2/(2*min(map(var,r)))
    debt = js
    for prob,u,(l,h),v in zip(weights,us,ds,r):
        assert 0<u<F(1,2)
        debt += prob*max((u-l)**2,(u-h)**2)/(2*var(min(u,l)))
        residual = (F(1,2)-RADIUS)-u-(1-2*u)*v
        post = (u+residual/(2*(1-v)),u-residual/(2*v))
        assert 0<min(post)<=u<=max(post)<1
        # The two posterior errors at the other endpoint swap roles.
        # On the interior each is linear-fractional without a pole.
        loc = min(map(var,post))
        debt += prob*residual**2/(8*var(v)*loc)
    # Lower bound on mean filtering variance under any protocol.
    # Squaring after transposition checks .325+2 sqrt(.1125*.2125) >= .625.
    assert 4*F(9,80)*F(17,80) >= (F(5,8)-F(13,40))**2
    alpha = F(1,10)
    slope = F(2,25)*c/F(3,5)+var(F(3,5)+c)-var(F(3,5))
    intercept = F(4,25)+F(2,75)+min(0,slope)*D
    minimum_debt = curvature*intercept/(1-alpha+curvature*alpha/2)
    # ln(2)<1, so the following is conservative for an excess of 1e-6 bits.
    upper = debt+F(1,10**6)
    min_cov = (curvature*(intercept-alpha*upper/2)/(1-alpha)-upper)/slope_max
    assert min_cov>0 and minimum_debt>upper
    def down(x):
        return (x*10**12).__floor__()
    def up(x):
        return -down(-x)
    return dict(c1=str(c),d_trial=[str(u) for u in us],w1=str(w),sign=sign,
                slack_upper_trillionths_nats=up(debt),
                wrong_sign_lower_trillionths_nats=down(minimum_debt),
                separation_lower_trillionths_nats=down(minimum_debt-debt),
                oriented_covariance_lower_trillionths=down(min_cov))


def certificate():
    old = json.loads((ROOT/"manuscript/reproduction/reference/persistent.json").read_text())
    assert __debug__, "run without -O"
    return dict(prior=["1/4","3/4"],excess_bits="1/1000000",
                examples=[check(row) for row in old["examples"] if row["c1"]!="3/25"])


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("proof checks require enabled assertions")
    print(json.dumps(certificate(),indent=2))
