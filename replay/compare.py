"""Compare objective-specific rules under every population total, with no ML stack."""
import argparse
from fractions import Fraction as Q
import json
from math import comb
from pathlib import Path
from statistics import mean
import csv
from audit.alerts import Alerts, Sequential, advance
from audit.core import hyper_interval
from audit.certify import certify
from .optimize import key
from .run import save

RULES = ("exact","anytime","target","uniform","minimax")


def profile(c,fn):
    fee,err,total = [[0]*(c.m+1) for _ in range(3)]
    paths = [1]
    for n in range(c.m+1):
        if n:
            paths = advance(paths)
        for j,count in enumerate(paths):
            if not count:
                continue
            answer = fn(n,j)
            if answer is None:
                continue
            paths[j] = 0
            for k in range(j,j+c.m-n+1):
                mass = count*comb(c.m-n,k-j)
                fee[k] += n*mass
                err[k] += mass*int(answer!=c.exact(c.m,k))
                total[k] += mass
    if any(v!=comb(c.m,k) for k,v in enumerate(total)):
        raise ArithmeticError("path counts")
    return ([Q(f,t) for f,t in zip(fee,total)],[Q(e,t) for e,t in zip(err,total)])


def scores(c,name,root):
    if c.exact(0,0) is not None:
        return ([Q(0)]*(c.m+1),[Q(0)]*(c.m+1))
    if name in ("minimax","uniform"):
        saved = json.loads((root/(key(c,name)+".json")).read_text())
        if (saved["interval"]!=list(c) or saved["objective"]!=name or Q(saved["risk"])!=Q(1,20)):
            raise ValueError("wrong policy context")
        cert = certify(saved)
        if cert["gap"]>=Q(1,10**6):
            raise ArithmeticError("verify the claimed optimization tolerance")
        return cert["expected"],cert["risk"]
    fn = {"exact":c.exact,
          "anytime":lambda n,j:c.decision(*hyper_interval(c.m,n,j,Q(1,20))),
          "target":Sequential(c).at}[name]
    return profile(c,fn)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("input","policies","output"):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    cache,records = {},[]
    with a.input.open() as f:
        for row in csv.DictReader(f):
            c = Alerts(*(int(row[x]) for x in Alerts._fields)).corridor()
            k = int(row["k"])
            out = {name:row[name] for name in ("source","seed","model","threshold")}
            out.update(n=c.m,required=int(c.exact(0,0) is None),reversal=abs(c.exact(c.m,k)))
            for name in RULES:
                if (c,name) not in cache:
                    cache[c,name] = scores(c,name,a.policies)
                fee,risk = cache[c,name]
                if max(risk)>Q(1,20):
                    raise ArithmeticError("risk failed")
                for metric,val in zip(("actual","mean","max","risk","worst_risk"),
                                      (fee[k],mean(fee),max(fee),risk[k],max(risk))):
                    out[name+"_"+metric] = round(float(val),12)
            records.append(out)
    a.output.mkdir(exist_ok=True,parents=True)
    save(a.output/"profiles.csv",records)
    for name in RULES:
        print(name,*[round(mean(r[name+"_"+x] for r in records),7)
                     for x in ("actual","mean","max","risk")],
              max(r[name+"_worst_risk"] for r in records))
    for category in ("required","reversal","sms","email"):
        use = [r for r in records if r.get(category) or r["source"]==category]
        print(category,len(use),*[round(mean(r["uniform_"+x] for r in use),6)
                                  for x in ("actual","risk")])
    print("uniform beats vs loses to CS",
          sum(r["uniform_actual"]<r["anytime_actual"] for r in records),
          sum(r["uniform_actual"]>r["anytime_actual"] for r in records))


if __name__=="__main__":
    main()
