import json
from fractions import Fraction as Q
from math import log2
from pathlib import Path
import unittest
from theory.bias import certificate
from theory.flow import Graph, entropy

ROOT = Path(__file__).resolve().parents[1]


class Controls(unittest.TestCase):
    def test_intervals(self):
        from decimal import Decimal,localcontext
        for n in range(2,25):
            for k in range(n+1):
                l,h = entropy(Q(k,n))
                self.assertLess(h-l,Q(1,10**15))
                if k==0 or k==n or 2*k==n:
                    self.assertEqual((l,h),(int(2*k==n),)*2)
                elif hasattr(Decimal,"ln"):
                    with localcontext() as ctx:
                        ctx.prec = 60
                        val = -sum((Decimal(m)/n)*(Decimal(m)/n).ln() for m in (k,n-k))/Decimal(2).ln()
                    self.assertTrue(l<=Q(val)<=h)

    def test_control(self):
        for sample,n in [("chain",4),("chain",5),("chain",100),("observed",4),("readout",2)]:
            graph = Graph(json.loads((ROOT/"examples"/(sample+".json")).read_text()),n)
            p = json.loads((ROOT/"results"/(sample+str(n)+".json")).read_text())
            r = graph.verify(p)
            l,h = Q(r["lower"]),Q(r["upper"])
            if sample=="chain":
                expected = max(0,(1-Q(4,5)**(n-1))/2-Q(1,4))
                self.assertEqual(r["flows"],4*n)
                self.assertTrue(l<=expected<=h)
                self.assertEqual(r["positive_certified"],n>4)
            elif sample=="observed":
                self.assertTrue(0<l<=h<Q(1,5))
            else:
                self.assertEqual(l,Q(1,2))
            self.assertLess(h-l,Q(1,100000))
            p["terminal"][0]=-1
            with self.assertRaises(ValueError):
                graph.verify(p)

    def test_slack(self):
        out = certificate()
        self.assertEqual(out,json.loads((ROOT/"results/bias.json").read_text()))
        self.assertEqual([x["sign"] for x in out["examples"]],[1,-1])
        for row in out["examples"]:
            self.assertGreater(row["separation_lower_trillionths_nats"],2_000_000)


if __name__=="__main__":
    unittest.main()
