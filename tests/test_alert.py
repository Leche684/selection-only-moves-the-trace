import csv
from fractions import Fraction as Q
from itertools import combinations,product
from math import comb
from pathlib import Path
import json
import random
import unittest
from audit.alerts import Alerts,Corridor,Sequential,evaluate,separate
from audit.certify import certify,choose,costs,dual
from audit.core import hyper_interval

ROOT = Path(__file__).resolve().parents[1]


def sequences(m,k):
    for ones in combinations(range(m),k):
        yield tuple(int(i in ones) for i in range(m))


def first(test,seq):
    for i in range(len(seq)+1):
        ans = test(i,sum(seq[:i]))
        if ans is not None:
            return i,ans
    raise ValueError("no decision")


class AlertTests(unittest.TestCase):
    def test_boundaries(self):
        rng = random.Random(5981)
        self.assertEqual(Alerts(2059,234,246,228,228,13).corridor().direction,0)
        self.assertEqual(Alerts(1721,687,726,639,636,47).corridor(),Corridor(47,27,35,-1))
        for _ in range(1200):
            n = rng.randint(1,25)
            data = [(rng.randrange(2),rng.randrange(2),rng.randrange(2)) for i in range(n)]
            a,b = sum(x for x,y,z in data),sum(y for x,y,z in data)
            if not a*b:
                continue
            t = sum(x*z for x,y,z in data)
            h = sum(x*y*z for x,y,z in data)
            m = sum((1-x)*y for x,y,z in data)
            table = Alerts(n,a,b,t,h,m)
            k = sum((1-x)*y*z for x,y,z in data)
            for fp,fn in ((Q(1),Q(1)),(Q(1,3),Q(5,2))):
                def loss(y,z):
                    return fp*y*(1-z)+fn*(1-y)*z
                f = sum(loss(y,z)-loss(x,z) for x,y,z in data)/n
                r = Q(sum(y*(1-z) for x,y,z in data),b)-Q(sum(x*(1-z) for x,y,z in data),a)
                self.assertEqual((f,r),table.gaps(k,fp,fn))
                for d in (Q(0),Q(1,10),max(Q(0),min(abs(r),abs(f)))):
                    if d>=1:
                        continue
                    c = table.corridor(d,fp=fp,fn=fn)
                    for i in range(m+1):
                        f0,r0 = table.gaps(i,fp,fn)
                        actual = int(f0>d and r0<-d)-int(f0<-d and r0>d)
                        self.assertEqual(c.exact(m,i),actual)
                        for j in (0,i):
                            states = set(c.exact(m,k) for k in range(j,i+1))
                            self.assertEqual(c.decision(j,i),next(iter(states)) if len(states)==1 else None)
                            if fp==fn==1 and c.direction:
                                self.assertEqual(c.decision(j,i),separate(table,j,i,d))
        for vals in ((1,1,2,0,1,0),(11,0,7,0,0,7),(50,10,4,9,1,0)):
            with self.assertRaises(ValueError):
                Alerts(*vals).validate()

    def test_all_paths(self):
        count = 0
        for m in range(1,9):
            for a in range(m+1):
                for b in range(a,m+1):
                    cor = Corridor(m,a,b,1)
                    seq = Sequential(cor)
                    for k in range(m+1):
                        costs = wrong = 0
                        for path in sequences(m,k):
                            n,val = first(seq.at,path)
                            costs += n
                            wrong += val!=int(a<=k<=b)
                            count += 1
                        self.assertEqual(evaluate(cor,k,"target"),(Q(costs,comb(m,k)),Q(wrong,comb(m,k))))
                        self.assertLessEqual(Q(wrong,comb(m,k)),Q(1,20))
                        e,risk = evaluate(cor,k,"exact")
                        self.assertFalse(risk)
                        if k<a:
                            self.assertEqual(e,Q((m-a+1)*(m+1),m-k+1))
                        elif k>b:
                            self.assertEqual(e,Q((b+1)*(m+1),k+1))
        print("Alert strings checked:",count)

    def test_census_and_prices(self):
        for m in range(2,8):
            for l in range(1,m+1):
                c = Corridor(m,l,m,-1)
                ambiguous = [(i,j) for i in range(m) for j in range(i+1) if c.exact(i,j) is None]
                keep = [[0,0] for _ in ambiguous]
                fee,err = costs(c,keep,8)
                self.assertEqual(err,[0]*(m+1))
                self.assertEqual(fee,[evaluate(c,k,"exact")[0] for k in range(m+1)])
                self.assertEqual(dual(c,Q(0),"uniform",[1]*(m+1),[10**6]*(m+1)),sum(fee)/(m+1))
                # The penalty is sufficiently large for this tiny graph.
                for u in range(m+1):
                    gamma = [int(i==u) for i in range(m+1)]
                    self.assertEqual(dual(c,Q(0),"minimax",gamma,[10**6]*(m+1)),fee[u])
        cert = json.loads((ROOT/"results/policies/47_27_35_-1_minimax.json").read_text())
        val = certify(cert)
        self.assertLess(val["gap"],Q(1,10**4))
        self.assertLessEqual(val["max_risk"],Q(1,20))
        rng = random.Random(5303)
        n,x = choose(cert,iter([0]*47),rng.randrange)
        self.assertIn(x,(0,-1))
        self.assertLessEqual(n,47)
        cert["policy"][0]=[-1,0]
        with self.assertRaises(ValueError):
            certify(cert)

    def test_randomized_recursion(self):
        # Sum all strings and both fair branches at ambiguous nodes independently.
        for m in range(2,7):
            c = Corridor(m,1,m-1,-1)
            states = [(n,j) for n in range(m) for j in range(n+1) if c.exact(n,j) is None]
            policy = [[1,1] if j%2 else [0,1] for i,j in states]
            fee,err = costs(c,policy,1)
            for k in range(m+1):
                cost = wrong = 0
                for y in sequences(m,k):
                    for bits in product([0,1],repeat=m):
                        def decide(n,j):
                            v = c.exact(n,j)
                            if v is not None:
                                return v
                            if not bits[n]:
                                return 0 if j%2 else c.direction
                        i,ans = first(decide,y)
                        cost += i
                        wrong += int(ans!=c.exact(m,k))
                self.assertEqual(fee[k],Q(cost,comb(m,k)*2**m))
                self.assertEqual(err[k],Q(wrong,comb(m,k)*2**m))


if __name__=="__main__":
    unittest.main()
