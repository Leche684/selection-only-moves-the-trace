"""Exact rational and outward integer checks for the persistent-mode examples.
Run with Python 3.9+ (no dependencies): python3 -B verify.py
Numerical assertions are independent of any neural network or stored solution.
"""
import json
import sys
from fractions import Fraction as F
from itertools import product

assert sys.flags.optimize == 0, "Run with assertions enabled"
A, D, a0 = F(3, 5), F(9, 40), F(1, 5)
b0, b1, L0, L1 = F(1, 5), F(1, 10), F(3, 20), F(13, 20)
SCALE = 10**37
DEPTH = 15


def floor_scaled(q, scale=SCALE):
    return (q.numerator * scale) // q.denominator


def ceil_scaled(q, scale=SCALE):
    return -floor_scaled(-q, scale)


def box(v, digits=13):
    x, y = v
    assert x <= y
    f = 10**digits

    def fmt(n):
        return ("-" if n < 0 else "") + str(abs(n)//f) + "." + str(abs(n)%f).zfill(digits)
    return [fmt(floor_scaled(x, f)), fmt(ceil_scaled(y, f))]


def log_close(x):
    # 1 <= x <= 2. Positive atanh series and geometric upper bound.
    assert 1 <= x <= 2
    v = (x-1)/(x+1)
    v2, term, total = v*v, v, F(0)
    for i in range(25):
        total += 2*term/(2*i+1)
        term *= v2
    return total, total + 2*term/(51*(1-v2))


ln2 = log_close(F(2))


def lg(x):
    k = 0
    while x < 1:
        k -= 1
        x *= 2
    while x > 2:
        k += 1
        x /= 2
    L, H = log_close(x)
    return k+L/ln2[1], k+H/ln2[0]


def entropy_at(x, side):
    return -x*lg(x)[1-side]-(1-x)*lg(1-x)[1-side]


def locate(r):
    xi = A*(b1-b0)+r*(L1-L0)

    def other(d):
        return (D*(A-r*d)-a0*d)/(A-a0-r*d)

    def residual(d):
        x = other(d)
        assert 0 < d < F(1, 2) and 0 < x < F(1, 2)
        assert (50*xi).denominator == (50*(A-r)).denominator == 1
        return (x/d)**30*((1-d)/(1-x))**int(50*(A-r))-F(2)**int(50*xi)

    lo, hi = F(1, 8), F(3, 8)
    assert residual(lo) > 0 > residual(hi)
    if xi == 0:
        lo = hi = D
    for _ in range(64):
        mid = (lo+hi)/2
        v = residual(mid)
        if v >= 0:
            lo = mid
        if v <= 0:
            hi = mid
    assert residual(lo) >= 0 >= residual(hi)
    u = (other(hi), other(lo))
    assert 0 < u[0] <= u[1] < F(1, 3)  # lambda=t0-b0 > 1-b0 > 0
    return xi, u, (lo, hi), (a0/(A-r*lo), a0/(A-r*hi))


def matrix(d0, d1, r, obs, upper):
    mat = []
    for z, L, b, a, c, d in [(0, L0, b0, a0, F(0), d0),
                              (1, L1, b1, F(3, 5), r, d1)]:
        for new_z in (0, 1):
            p = []
            for e in (0, 1):
                q, l = a+c*e, L+b*e
                p.append((q if new_z else 1-q)*(l if obs else 1-l))
            vals = [p[0]+x*(p[1]-p[0]) for x in d]
            mat.append(ceil_scaled(max(vals)) if upper else floor_scaled(min(vals)))
    return tuple(mat)


def chi_bounds(u, v, r, w):
    # Past observation words. The initial mode is revealed for the lower
    # bound and all past before the word is erased for the upper bound.
    # f(x,y)=xy/(x+y) is coordinatewise increasing and concave homogeneous.
    W = (floor_scaled(1-w[1]), floor_scaled(w[0]))
    low = [matrix(u, v, r, l, False) for l in (0, 1)]
    high = [matrix(u, v, r, l, True) for l in (0, 1)]
    for i in range(2):
        assert sum(row[j] for row in low for j in (2*i, 2*i+1)) <= SCALE
        assert sum(row[j] for row in high for j in (2*i, 2*i+1)) >= SCALE

    def down(x, y):
        return (x*y)//(x+y) if x+y else 0

    def up(x, y):
        return (x*y+x+y-1)//(x+y) if x+y else 0

    def dfs(n, x, y, h, k, m, t):
        if n == 0:
            return down(x, y)+down(h, k), up(m, t)
        lo = hi = 0
        for (a,b,c,d), (aa,bb,cc,dd) in zip(low, high):
            L,H = dfs(n-1, (x*a+y*c)//SCALE, (x*b+y*d)//SCALE,
                      (h*a+k*c)//SCALE, (h*b+k*d)//SCALE,
                      (m*aa+t*cc+SCALE-1)//SCALE, (m*bb+t*dd+SCALE-1)//SCALE)
            lo += L
            hi += H
        return lo, hi

    l,h = dfs(DEPTH, W[0], 0, 0, W[1], ceil_scaled(1-w[0]), ceil_scaled(w[1]))
    return F(l,SCALE), F(h,SCALE)


def example(r):
    xi, u, v, w = locate(r)
    for j in (0,1):
        assert (1-w[j])*u[1-j]+w[j]*v[j] == D
    delta = (v[0]-u[1], v[1]-u[0])
    chi = chi_bounds(u,v,r,w)
    qmin = min(q*(1-q) for q in (a0, F(3,5), F(3,5)+r))
    assert qmin <= chi[0] <= chi[1] < min(x*(1-x) for x in w)
    vals = [x*y for x,y in product(delta,chi)]
    sb = (min(vals), max(vals))
    if xi > 0:
        assert sb[1] < 0
    elif xi < 0:
        assert sb[0] > 0
    else:
        assert sb == (0,0)
    f = []
    for (L,b),d in zip(((L0,b0),(L1,b1)),(u,v)):
        f.append((1+L+b*d[0]-entropy_at(d[1],1),
                  1+L+b*d[1]-entropy_at(d[0],0)))
    R = (min((1-x)*f[0][0]+x*f[1][0] for x in w),
         max((1-x)*f[0][1]+x*f[1][1] for x in w))
    gl = 2*qmin*min(x*x for x in delta)/ln2[1]
    return dict(c1=str(r), Xi=str(xi), d0=box(u), d1=box(v), w1=box(w),
                S=box(sb), chi=box(chi), R_J=box(R),
                excess_floor_lower=box((gl,gl),16)[0], chi_min=str(qmin))


def radius_check(r, rho, direction):
    orig = []
    for e,z in product((0,1), repeat=2):
        p = a0 if not z else F(3,5)+e*r
        l = L0+b0*e if not z else L1+b1*e
        orig.append([(1-p)*(1-l), (1-p)*l, p*(1-l), p*l])
    assert min(map(min,orig)) == F(3,100) > rho
    def evaluate(eps):
        rows = []
        for row,sgn in zip(orig, (1,-1,-1,1)):
            t = direction*sgn*eps
            q = [row[0]-t,row[1],row[2],row[3]+t]
            assert sum(q)==1 and min(q)>0
            assert sum(abs(x-y) for x,y in zip(q,row))==2*eps
            rows.append(q)
        p = [q[2]+q[3] for q in rows]
        l = [q[1]+q[3] for q in rows]
        vals = [1-p[1]+p[0], 1-p[3]+p[2], l[1]-l[0], l[3]-l[2]]
        a,b,c,d=vals
        assert min(vals)>0
        assert a*d-b*c == A*(b1-b0)+r*(L1-L0)+direction*2*(2*A-r+F(9,10))*eps
        return a*d-b*c
    assert evaluate(rho)==0
    assert evaluate(rho-F(1,100000))*direction < 0 < evaluate(rho+F(1,100000))*direction
    return dict(c1=str(r), radius_sup=str(rho), Xi_at_radius="0", reverse_beyond=True)


def gate_checks():
    # 1-h(1/7) < 1.6(1-h(1/5)), 2**2.5 < 6 and the uniform logit bounds.
    assert 6**150*5**280 < 2**553*7**175 and 2**5 < 6**2
    assert F(2) < F("2.2")-F(".06")/F(".48") < F("2.2")+F(".06")/F(".48") < F("2.5")
    assert F(".6")*(F(".525")-F(".55"))+F(".06")*(F(".30")-F(".05"))==0
    assert F(".6")-F(".12")==F(".48")
    count = 0
    for q0,q1 in product([F(i,8) for i in range(5)], repeat=2):
        g = q0+q1
        for p,d0,d1 in product([F(i,6) for i in range(1,6)], repeat=3):
            total = 0
            for qx,qy in ((q0,q1),(q1,q0)):
                a,b,c,d = (1-p)*qx*(1-d0), p*qx*(1-d1), (1-p)*qy*d0, p*qy*d1
                mass = a+b+c+d
                if mass:
                    total += d-(c+d)*(b+d)/mass
            x = p*(1-p)*(d1-d0)
            r = (1-p)*d0+p*d1
            factor = g*q0*q1/(r*(1-r)*g*g+(1-2*r)**2*q0*q1) if g else 0
            assert total == x*factor
            assert max(0,2*g-1) <= factor <= g
            if q0 == q1:
                assert factor==g
            if not q0 or not q1:
                assert factor==0
            count += 1
    return dict(four_cell_checks=count, critical_c1="3/50", entropy_inequality=True)


def checks():
    # Exact sign identity for a finite grid of feasible transition tables
    # and rational secant slopes (the proof covers the whole interval).
    count = 0
    vals = [F(i,5) for i in range(1,5)]
    for x0,x1,y0,y1 in product(vals,repeat=4):
        alpha,dc = 1-x1+x0,(y1-x1)-(y0-x0)
        for L00,L01,L10,L11 in product(vals,repeat=4):
            db,dl = L11-L01-L10+L00,L01-L00
            xi = alpha*db+dc*dl
            for slope in (F(1,10),F(1,2),F(9,10)):
                den = alpha-dc*slope
                theta = (dl+slope*db)/den
                assert den > 0 and den*(db+dc*theta)==xi
                count += 1
    assert F(6,100)-F(16,100)*F(3,8) == 0
    assert (F("0.11680328855")-F("0.11680074462"))/F(".0036") > F(".0007066")
    return count


if __name__ == "__main__":
    data = dict(arithmetic="rational and directed integer bounds", depth=DEPTH,
                words_per_case=2**DEPTH, grid_checks=checks(), gate=gate_checks(),
                sharp_radii=[radius_check(F(0),F(1,70),1),radius_check(F(6,25),F(1,62),-1)],
                examples=[example(r) for r in (F(0), F(3,25), F(6,25))])
    print(json.dumps(data, indent=2))

