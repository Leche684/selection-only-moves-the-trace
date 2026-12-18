"""Design optional policies or independently verify the deposited artifact."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
from statistics import mean
from audit.alerts import Alerts
from audit.certify import certify
from .run import save

MODES = ("uniform","minimax")


def key(cor,mode):
    return "_".join(map(str,(*cor,mode)))


def build(cases,out):
    from audit.design import design
    from audit.columns import design_columns
    for cor in sorted(set(cases)):
        for mode in MODES:
            path = out/(key(cor,mode)+".json")
            if not path.exists():
                solve = design_columns if cor.m>=70 else design
                cert = solve(cor,objective=mode,bits=32)
                print(key(cor,mode),float(certify(cert)["gap"]),flush=True)
                with path.open("x") as f:
                    json.dump(cert,f,separators=(",",":"))
                    f.write("\n")


def replay(raw,folder,output,optimize=False):
    with raw.open() as f:
        rows = list(csv.DictReader(f))
    def test(row):
        return Alerts(*(int(row[k]) for k in Alerts._fields)).corridor()
    eligible = [r for r in rows if test(r).exact(0,0) is None]
    if optimize:
        folder.mkdir(exist_ok=True,parents=True)
        build([test(r) for r in eligible],folder)
    cached,results = {},[]
    for r in rows:
        c = test(r)
        k = int(r["k"])
        row = dict(source=r["source"],seed=r["seed"],model=r["model"],threshold=r["threshold"],
                   m=c.m,unresolved=int(c.exact(0,0) is None))
        for mode in MODES:
            file = key(c,mode)
            if not row["unresolved"]:
                low=hi=gap=cost=risk=maxrisk=Q(0)
                keep=Q(1)
            else:
                if file not in cached:
                    data = json.loads((folder/(file+".json")).read_text())
                    if data["interval"]!=list(c) or data["objective"]!=mode or Q(data["risk"])!=Q(1,20):
                        raise ValueError("certificate context mismatch")
                    cached[file] = certify(data)
                s = cached[file]
                low,hi,gap,keep,maxrisk = [s[t] for t in ("lower","upper","gap","keep","max_risk")]
                cost,risk = s["expected"][k],s["risk"][k]
            for name,value in zip(("lower","upper","gap","keep","maxrisk","cost","risk"),
                                  (low,hi,gap,keep,maxrisk,cost,risk)):
                row[mode+"_"+name] = round(float(value),12)
        results.append(row)
    print("all certificates",len(cached),"panels",len(rows),"nontrivial",len(eligible))
    for mode in MODES:
        print(mode, {k:round(fn(r[mode+"_"+k] for r in results),10) for k,fn in
                     (("upper",mean),("gap",max),("cost",mean),("risk",mean),("maxrisk",max),("keep",min))})
    output.mkdir(exist_ok=True,parents=True)
    save(output/"optimized.csv",results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panels",type=Path)
    p.add_argument("policies",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--solve",action="store_true",help="use a fresh folder to rerun the LP")
    a = p.parse_args()
    replay(a.panels,a.policies,a.output,a.solve)


if __name__=="__main__":
    main()
