"""User-facing paths, independent of the optional ML stack."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CliTest(unittest.TestCase):
    def run_cmd(self,*args,fail=False):
        res = subprocess.run([sys.executable,"-B","-m","audit",*args],
                             cwd=ROOT,capture_output=True,text=True)
        if fail:
            self.assertNotEqual(res.returncode,0)
            self.assertNotIn("Traceback",res.stderr)
            return None
        self.assertEqual(res.returncode,0,res.stderr)
        return json.loads(res.stdout)

    def test_cli(self):
        self.assertEqual(self.run_cmd("counts","1721","687","726","639","636","47")["reversal_hits"],[27,35])
        self.run_cmd("counts","1721","687","726","639","636","47","--hits","1",fail=True)
        self.assertEqual(self.run_cmd("inspect","examples/flags.csv")["reversal_hits"],[5,5])
        self.assertEqual(self.run_cmd("inspect","examples/paired.csv")["remaining"],3)
        self.run_cmd("inspect","examples/paired.csv","--binary",fail=True)

    def test_bad_gate(self):
        with tempfile.TemporaryDirectory() as td:
            for name in ("flags","paired"):
                lines = (ROOT/"examples"/(name+".csv")).read_text().splitlines()
                for invalid in ("01","+1","-0","２"):
                    fields = lines[1].split(",")
                    fields[-2] = invalid
                    file = Path(td)/(name+".csv")
                    file.write_text("\n".join([lines[0],",".join(fields)]+lines[2:])+"\n")
                    self.run_cmd("inspect",file,fail=True)

    def test_prefix(self):
        with tempfile.TemporaryDirectory() as td:
            for method in ("target","anytime","exact"):
                folder = Path(td)/method
                src = "examples/flags.csv"
                plan = self.run_cmd("plan",src,folder,"--method",method)
                key = plan["plan_sha256"]
                self.assertEqual(self.run_cmd("check",src,folder,"--hash",key)["decision"],"unresolved")
                self.run_cmd("check",src,folder,"--hash","wrong",fail=True)
                self.run_cmd("plan",src,folder,fail=True)
                p = folder/"queue.csv"
                items = p.read_text().splitlines()
                p.write_text("\n".join([items[0],items[1],items[2]+"1"]+items[3:])+"\n")
                self.run_cmd("check",src,folder,fail=True)
                p.write_text("\n".join([items[0]]+[s+"1" for s in items[1:]])+"\n")
                result = self.run_cmd("check",src,folder)
                self.assertIn("excluded",result["decision"])
            src = "examples/paired.csv"
            d = Path(td)/"general"
            meta = self.run_cmd("plan",src,d,"--method","anytime","--budget","2")
            self.assertEqual(meta["requested"],2)
            steps = (d/"queue.csv").read_text().splitlines()
            (d/"queue.csv").write_text("\n".join([steps[0]]+[s+"A" for s in steps[1:]])+"\n")
            self.assertIn("simultaneous",self.run_cmd("check",src,d))
            self.run_cmd("check","examples/flags.csv",d,fail=True)
            (d/"queue.csv").write_text("\n".join(steps[::-1]))
            self.run_cmd("check",src,d,fail=True)

    def test_opt(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/"origin.csv"
            # Reconstruct a valid baseline with the email example's counts.
            patterns = [(636,"1,1,1"),(43,"1,1,0"),(3,"1,0,1"),(5,"1,0,0"),
                        (47,"0,1,"),(987,"0,0,")]
            lines = [s for n,s in patterns for _ in range(n)]
            src.write_text("id,ga,gb,truth\n"+"".join(f"t{i},{s}\n" for i,s in enumerate(lines)))
            d = Path(td)/"study"
            key = self.run_cmd("plan",src,d,"--method","optimized","--policy",
                               "results/policies/47_27_35_-1_uniform.json")["plan_sha256"]
            p = d/"queue.csv"
            ids = p.read_text().splitlines()
            p.write_text("\n".join([ids[0]]+[line+"1" for line in ids[1:]])+"\n")
            res = self.run_cmd("check",src,d,"--hash",key)
            self.assertNotEqual(res["decision"],"unresolved")
            self.assertEqual(res,self.run_cmd("check",src,d,"--hash",key))
            self.run_cmd("plan",src,Path(td)/"new","--method","optimized","--alpha","0.01",
                         "--policy","results/policies/47_27_35_-1_minimax.json",fail=True)


if __name__=="__main__":
    unittest.main()
