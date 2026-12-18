"""Independent primal construction for the aggregate bound and edge cases."""
from fractions import Fraction as Q
import random
import unittest
from audit.mix import populations, lower, trace


def greedy(rows,eps,limit):
    # Maximize the B error rate at an upper cap on A error and
    # max group gap <= eps. Give B a free eps in each common group,
    # then spend A mass in decreasing B/A order.
    total = sum((b*(eps if a else 1) for a,b in rows),Q(0))
    for _,a,b in sorted(((b/a,a,b) for a,b in rows if a),reverse=True):
        share = min(1-eps,limit/a)
        total += b*share
        limit -= a*share
    return total


class Trial(unittest.TestCase):
    def test_bound(self):
        rng = random.Random(200315)
        for _ in range(1200):
            data = [(rng.randrange(8),rng.randrange(8)) for _ in range(rng.randint(1,7))]
            if any(sum(v)==0 for v in zip(*data)):
                continue
            a,b,rows = populations(data)
            def band(n):
                i,j = sorted(rng.randrange(n+1) for _ in range(2))
                return (i,j) if rng.randrange(2) else (i,i)
            u,v = band(a),band(b)
            l = lower(data,u,v)
            def feasible(t):
                high = greedy(rows,t,Q(u[1],a))
                low = 1-greedy(rows,t,1-Q(u[0],a))
                return high>=Q(v[0],b) and low<=Q(v[1],b)
            t = l["min_gap"]
            self.assertTrue(feasible(t))
            if t:
                self.assertFalse(feasible(t-Q(1,10**9)))
            self.assertEqual(t,lower([(y,x) for x,y in data],v,u)["min_gap"])

    def test_cases(self):
        self.assertEqual(lower([(202,169),(706,739)],168,200)["min_gap"],Q(2131,80131))
        self.assertFalse(lower([(5,0),(0,3)],5,0)["min_gap"])
        k = trace([(55,55,0,0),(45,46,45,46)],101)
        self.assertEqual(k["within"],0)
        self.assertEqual(k["pooled"],k["selection"]/2+k["correction"])
        self.assertGreater(k["pooled"],k["selection"]/2)
        for bad in [[],[(-1,1)],[(1,0)],[(True,2)]]:
            with self.assertRaises(ValueError):
                lower(bad,0,0)
        with self.assertRaises(ValueError):
            lower([(1,2)],1,(2,1))
        with self.assertRaises(ValueError):
            trace([(1,0,0,0),(0,2,0,0)],2)
