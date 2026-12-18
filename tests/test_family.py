"""Compare the retrospective formula with brute-force stopping certificates."""
import csv
from fractions import Fraction as Q
from itertools import combinations,permutations,product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from audit.alerts import Corridor
from audit.floor import cover, minimum
from audit.family import Family,read_batch

ROOT = Path(__file__).resolve().parents[1]


class FamilyTest(unittest.TestCase):
    def test_floor(self):
        rng = random.Random(8791)
        for _ in range(450):
            p,n = rng.randint(1,6),rng.randint(1,9)
            cells = []
            for i in range(n):
                lo,hi = sorted([rng.randrange(p),rng.randrange(p)])
                cells.append(((2**(1+hi)-2**lo),1,rng.randrange(2)))
            sizes = [sum(1 for mask,_,y in cells if mask&(1<<j)) for j in range(p)]
            cors = []
            for m in sizes:
                l,h = sorted([rng.randint(0,m) for _ in range(2)])
                cors.append(Corridor(m,l,h,1))
            def enough(indices):
                for j,c in enumerate(cors):
                    seen = [cells[i][2] for i in indices if cells[i][0]&(1<<j)]
                    if c.exact(len(seen),sum(seen)) is None:
                        return False
                return True
            brute = next(k for k in range(n+1) if any(map(enough,combinations(range(n),k))))
            self.assertEqual(sum(t[0] for t in minimum(cors,cells,list(range(p)))),brute)
        with self.assertRaises(ValueError):
            minimum([Corridor(1,1,1,1)]*3,[(5,1,0),(2,1,1)],[0,1,2])
        with self.assertRaises(ValueError):
            cover([2],{(0,0):1})

    def test_shared(self):
        names,tables,masks,_ = read_batch(ROOT/"examples/family.csv")
        ids = list(masks)
        for method in ("anytime","target","exact"):
            f = Family(tables,method,Q(0),Q(1,5))
            for bits in product((0,1),repeat=len(ids)):
                y = dict(zip(ids,bits))
                gold = [c.exact(c.m,sum(y[k] for k in ids if masks[k]&(1<<i)))
                        for i,c in enumerate(f.cors)]
                bad = 0
                for perm in permutations(ids):
                    result,cost,used,pending = f.run(perm,masks,y.__getitem__)
                    self.assertLessEqual(used,sum(cost))
                    self.assertIsNone(pending)
                    bad += result!=gold
                self.assertLessEqual(Q(bad,720),0 if method=="exact" else Q(1,5))
                if method=="exact":
                    for order in ("initial","live"):
                        self.assertEqual(f.run(ids,masks,y.__getitem__,order)[0],gold)
                else:
                    with self.assertRaises(ValueError):
                        f.run(ids,masks,y.__getitem__,"live")

    def test_commands(self):
        def call(name,path,*options,fail=False):
            r = subprocess.run([sys.executable,"-B","-m","audit.family",name,
                "examples/family.csv",path,*options],cwd=ROOT,text=True,capture_output=True)
            if fail:
                self.assertNotEqual(r.returncode,0)
                self.assertNotIn("Traceback",r.stderr)
            else:
                self.assertEqual(r.returncode,0,r.stderr)
                return json.loads(r.stdout)
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)/"check"
            call("plan",folder,"--method","target","--priority","initial",fail=True)
            r = call("plan",folder,"--priority","live")
            h = r["plan_sha256"]
            call("check",folder,"--hash","changed",fail=True)
            self.assertIsNotNone(r["next_id"])
            while r["next_id"] is not None:
                with (folder/"reviews.csv").open("a") as f:
                    print(r["next_id"]+",0",file=f)
                r = call("check",folder,"--hash",h)
            self.assertTrue(all("excluded" in x["decision"] for x in r["comparisons"].values()))
            with (folder/"reviews.csv").open("a") as f:
                print("extra,1",file=f)
            call("check",folder,fail=True)
