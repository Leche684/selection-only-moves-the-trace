"""Exploratory stronger CS baseline. Use the design only, never the actual total."""
from fractions import Fraction as Q
from pathlib import Path
from statistics import mean
import argparse
import csv
from audit.alerts import Alerts
from audit.core import hyper_interval
from .compare import profile
from .run import save


def choose(c):
    # Simulate each fixed rule on EVERY total. A large nominal level does not
    # confer 95% interval coverage. Only the resulting membership decision
    # is accepted, and only with exact uniform risk <= 1/20.
    if c.exact(0,0) is not None:
        return Q(1,20),[Q(0)]*(c.m+1),[Q(0)]*(c.m+1)
    choices = []
    for level in range(5,100,5):
        f,e = profile(c,lambda n,j: c.decision(*hyper_interval(c.m,n,j,Q(level,100))))
        if max(e)<=Q(1,20):
            choices.append((mean(f),max(e),Q(level,100),f,e))
    best = min(choices)
    return best[2:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args()
    with (a.root/"alerts.csv").open() as f:
        panels = list(csv.DictReader(f))
    with (a.root/"profiles.csv").open() as f:
        reference = list(csv.DictReader(f))
    results,cache = [],{}
    for t,r in zip(panels,reference):
        c = Alerts(*(int(t[k]) for k in Alerts._fields)).corridor()
        k = int(t["k"])
        if any(t[z]!=r[z] for z in ("source","model","seed","threshold")):
            raise ValueError("comparison order")
        if c not in cache:
            cache[c] = choose(c)
        level,cost,risk = cache[c]
        if float(mean(cost))+1e-6<float(r["uniform_lower"] if "uniform_lower" in r else r["uniform_mean"]):
            raise ArithmeticError("LP sanity")
        d = {field:r[field] for field in ("source","seed","model","threshold","required")}
        for name,val in zip(("nominal","mean","worst","actual","risk","maxrisk"),
                            (level,mean(cost),max(cost),cost[k],risk[k],max(risk))):
            d[name] = round(float(val),12)
        d["gain"] = round(float(cost[k])-float(r["uniform_actual"]),10)
        results.append(d)
    save(a.output/"calibrated.csv",results)
    for s in [results,[r for r in results if int(r["required"])]]:
        print(len(s),*[round(mean(v[t] for v in s),8) for t in ("mean","worst","actual","risk","gain")],
              max(v["maxrisk"] for v in s),sum(v["gain"]>0 for v in s),sum(v["gain"]<0 for v in s))


if __name__=="__main__":
    main()
