"""Independent checks. python3 -B -m unittest discover -s tests -v"""
import itertools as it
import random
import unittest
from collections import Counter
from fractions import Fraction as F
from math import comb, factorial
from audit.core import (Row, Base, split, full_region, verdict, min_reported, ranges,
                        legacy_schedule, widths, allocation, hyper_interval, tighten,
                        confidence_region, free_box, optimize)


def brute(rows, labels):
    """Recalculate both error gaps directly by evaluating completed tables."""
    out = set()
    for fill in it.product(*[(r.truth,) if r.truth else labels for r in rows]):
        n = len(rows)
        na, nb = sum(r.ga for r in rows), sum(r.gb for r in rows)
        f = sum((r.b != y)-(r.a != y) for r, y in zip(rows, fill))
        r = (na*sum(t.gb*(t.b != y) for t,y in zip(rows, fill))
             - nb*sum(t.ga*(t.a != y) for t,y in zip(rows, fill)))
        out.add((f, r, nb*na*f-n*r))
    return out


def expected_bounds(pts):
    return tuple((min(seq), max(seq)) for seq in zip(*pts))


def populations(box):
    return [p for p in it.product(*(range(l,h+1) for l,h in zip(box.lo,box.hi)))
            if sum(p) == box.m]


class AuditTests(unittest.TestCase):
    def compare(self, rows, alphabet, margin):
        b, g = split(rows, len(alphabet)==2)
        boxes = full_region({k:len(v) for k,v in g.items()},len(alphabet)==2)
        pts = brute(rows, alphabet)
        result = verdict(b,boxes,margin)
        self.assertEqual(result.bounds,expected_bounds(pts))
        for i,s in enumerate([1,-1]):
            flags = [s*f > b.n*margin and -s*r > b.scale*margin for f,r,_ in pts]
            self.assertEqual(result.possible[i],any(flags))
            self.assertEqual(result.required[i],all(flags))
            if any(flags):
                self.assertTrue(result.rectangle[i])
            needed = int(b.n*margin)+1
            best = min((s*r for f,r,_ in pts if s*f>=needed),default=None)
            self.assertEqual(min_reported(b,boxes,s,needed),best)

    def test_exhaustive(self):
        # Each label is only relevant as A, B, or neither. Relabel A as x per row.
        checked=0
        for alphabet in ("xy","xyz"):
            for n in (1,2,3):
                types = [(a,b,g,h,y) for a in 'x' for b in 'xy'
                         for g,h in it.product((0,1),repeat=2) for y in ''+'?'+alphabet]
                for cfg in it.combinations_with_replacement(types,n):
                    if not all(any(row[j] for row in cfg) for j in [2,3]):
                        continue
                    rows=[Row(str(i),a,b,g,h,'' if y=='?' else y)
                          for i,(a,b,g,h,y) in enumerate(cfg)]
                    for margin in (F(0),F(1,3)):
                        self.compare(rows,alphabet,margin)
                        checked+=1
        print("Exhaustive small batch/margin checks:",checked)

    def test_random(self):
        rng=random.Random(113)
        for _ in range(1400):
            alphabet=rng.choice(('xy','xyz'))
            n=rng.randrange(3,9)
            rows=[Row(str(i),rng.choice(alphabet),rng.choice(alphabet),
                      int(i==0 or rng.randrange(2)),int(i==1 or rng.randrange(2)),
                      rng.choice(['','','',rng.choice(alphabet)])) for i in range(n)]
            self.compare(rows,alphabet,rng.choice([F(0),F(1,100),F(1,4),F(1,8)]))

    def test_joint_regions(self):
        # Independent projection checks for bounded category counts, even off center.
        rng=random.Random(501)
        for _ in range(1800):
            base=Base(71,29,31,rng.randrange(-6,7),rng.randrange(-32,33))
            keys=rng.choice([('D00','D01','E01'),('D00','D01','D10','D11','E11')])
            boxes={}
            pts={(base.f,base.r)}
            for k in keys:
                m=rng.randrange(1,6)
                p=rng.choice(populations(free_box(k,m)))
                box=tighten(m,[rng.randint(0,x) for x in p],[rng.randint(x,m) for x in p])
                boxes[k]=box
                a,b=int(k[1])*base.nb,int(k[2])*base.na
                inc={(x[0]-x[1],a*x[0]-b*x[1]) if k[0]=='D' else (0,x[0]*(a-b))
                     for x in populations(box)}
                pts={(i+x,j+y) for (x,y),(i,j) in it.product(inc,pts)}
            pts={(f,r,base.scale*f-r*base.n) for f,r in pts}
            res=verdict(base,boxes,F(1,100))
            self.assertEqual(res.bounds,expected_bounds(pts))
            for i,s in enumerate((1,-1)):
                self.assertEqual(min_reported(base,boxes,s,1),
                                 min((s*r for f,r,_ in pts if s*f>=1),default=None))
                self.assertEqual(res.possible[i],any(s*f>=1 and -s*r*100>base.scale for f,r,_ in pts))

    def test_legacy_order(self):
        checked=0
        for nb in (3,7,12):
            b=Base(18,6,nb,0,0)
            for sizes in it.product(range(5),repeat=3):
                sizes=dict(zip(("D01","D00","E01"),sizes))
                order=legacy_schedule(b,sizes)
                for k in range(len(order)+1):
                    def obj(plan):
                        d,h,e=(sizes[c]-plan.get(c,0) for c in sizes)
                        return max(2*(d+h)*nb,(d+e)*b.n)
                    truth=min(obj(dict(zip(sizes,q))) for q in it.product(
                        *(range(v+1) for v in sizes.values())) if sum(q)==k)
                    self.assertEqual(obj(Counter(order[:k])),truth)
                    self.assertEqual(obj(allocation(b,sizes,k)),truth)
                    checked+=1
        print("Legacy minimax prefix checks:",checked)

    def test_general_order(self):
        rng=random.Random(312)
        for _ in range(180):
            b=Base(40,rng.randint(1,40),rng.randint(1,40),0,0)
            keys=[''.join(t) for t in it.product('DE','01','01')]
            sizes={key:rng.randrange(3) for key in keys}
            binary=bool(rng.randrange(2))
            budget=rng.randint(0,sum(sizes.values()))
            def values(plan):
                boxes=full_region({k:sizes[k]-plan.get(k,0) for k in keys},binary)
                f,r,t=[v-u for u,v in ranges(b,boxes)]
                return f,r,t,max(f*b.scale,r*b.n)
            opts=[values(dict(zip(keys,s))) for s in it.product(
                *[range(1+sizes[c]) for c in keys]) if sum(s)==budget]
            for j,target in enumerate(["full","reported","distortion","joint"]):
                plan=allocation(b,sizes,budget,binary,target)
                self.assertLessEqual(sum(plan.values()),budget)
                self.assertEqual(values(plan)[j],min(s[j] for s in opts))

    def test_confidence(self):
        cases=0
        for alpha in (F(1,20),F(1,5),F(1,2)):
            for m in range(1,14):
                iv={}
                for n in range(m+1):
                    for x in range(n+1):
                        # All K tested by brute force, without bisection.
                        good=[k for k in range(x,m-(n-x)+1) if
                              F(comb(k,x)*comb(m-k,n-x),comb(m,n))*(n+1)>=alpha]
                        iv[n,x]=hyper_interval(m,n,x,alpha)
                        self.assertEqual(good,list(range(iv[n,x][0],iv[n,x][1]+1)))
                for k in range(m+1):
                    caught=0
                    for subset in it.combinations(range(1,m+1),k):
                        successes=set(subset)
                        x=0
                        for n in range(1,m+1):
                            x+=int(n in successes)
                            l,u=iv[n,x]
                            if not l<=k<=u:
                                caught+=1
                                break
                        cases+=1
                    self.assertLessEqual(F(caught,comb(m,k)),alpha)
        print("Binary ordered sampling paths checked:",cases)

    def test_failures_and_ties(self):
        for rows in [[Row('u','x','y',0,1)], [Row('u','x','y',1,1)]*2,
                     [Row('u','','x',1,1)],[Row('u','x','y',3,1)]]:
            with self.assertRaises(ValueError):
                split(rows)
        with self.assertRaises(ValueError):
            split([Row('u','x','y',1,1,'z')],True)
        with self.assertRaises(ValueError):
            tighten(2,[1,1,1],[2,2,2])
        # Comparing marginal bounds would be wrong for identical gates.
        b,g=split([Row("i","x","y",1,1)])
        x=verdict(b,full_region({"D11":1}),F(0))
        self.assertEqual(x.rectangle,(True,True))
        self.assertEqual(x.possible,(False,False))
        # At half coverage an old-reject/new-release disagreement is inert for F-R
        # only in the binary case.
        b=Base(10,5,5,0,0)
        self.assertEqual(widths(b,'D01',True)[2],0)
        self.assertGreater(widths(b,'D01',False)[2],0)
        self.assertGreater(widths(b,'E01')[2],0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
