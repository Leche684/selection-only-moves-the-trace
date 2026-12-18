"""Shared screening on frozen nine-candidate families."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction as Q
import hashlib
from pathlib import Path
from random import Random
from statistics import mean
from audit.alerts import Alerts,evaluate
from audit.family import Family
from .run import save


def group(file):
    table = defaultdict(list)
    with file.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            table[r["source"],r["seed"]].append(r)
    return table


def run(name,panels,cells,reps):
    tables = [Alerts(*(int(row[k]) for k in Alerts._fields)).validate() for row in panels]
    totals = [int(r["k"]) for r in panels]
    if len(tables)!=9 or len(set((r.n,r.a,r.t) for r in tables))!=1:
        raise ValueError("need the matched family")
    masks,hidden = [],[]
    for r in cells:
        mask,m,k = (int(r[x]) for x in ("mask","m","k"))
        if not 0<mask<(1<<len(tables)) or not 0<=k<=m:
            raise ValueError("bad membership counts")
        masks.extend([mask]*m)
        hidden.extend([1]*k+[0]*(m-k))
    for i,(a,k) in enumerate(zip(tables,totals)):
        values = [s for mask,s in zip(masks,hidden) if mask & (1<<i)]
        if len(values)!=a.m or sum(values)!=k:
            raise ArithmeticError("membership totals disagree")
    studies = {method:Family(tables,method) for method in ("separate","exact","anytime","target")}
    exact = studies["exact"]
    truth = [c.exact(c.m,k) for c,k in zip(exact.cors,totals)]
    data = {method:[] for method in studies}
    order = list(range(len(masks)))
    rng = Random(int.from_bytes(hashlib.sha256(("family-v1/"+"/".join(name)).encode()).digest(),"big"))
    for rep in range(reps):
        perm = order.copy()
        rng.shuffle(perm)
        for method,study in studies.items():
            actions,ct,used,_ = study.run(perm,masks,hidden.__getitem__)
            data[method].append((used,sum(ct),int(actions!=truth)))
        if data["exact"][-1][0]>data["separate"][-1][0]:
            raise ArithmeticError("joint comparison should not require more labels")
    out = []
    for method,study in studies.items():
        risk = expected = Q(0)
        for i,(tab,c,k) in enumerate(zip(tables,study.cors,totals)):
            fee,prob = evaluate(c,k,method,risk=study.alpha or Q(1,20),alerts=tab)
            expected += fee
            risk += prob
        if risk>Q(1,20):
            raise ArithmeticError("risk split failed")
        size,noshare,mistakes = zip(*data[method])
        if not study.alpha and any(mistakes):
            raise ArithmeticError("erroneous exact outcome")
        out.append(dict(source=name[0],seed=name[1],method=method,permutations=reps,
                        union=len(masks),nontrivial=exact.active.bit_count() if hasattr(int,"bit_count")
                        else bin(exact.active).count("1"),initial=sum(bool(mask&exact.active) for mask in masks),
                        distinct=round(float(mean(size)),8),charged=round(float(mean(noshare)),8),
                        charged_exact=round(float(expected),8),wrong=sum(mistakes),
                        union_bound=round(float(risk),12)))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--reps",type=int,default=500)
    a = p.parse_args()
    rows = group(a.root/"alerts.csv")
    memberships = group(a.root/"overlap.csv")
    if rows.keys()!=memberships.keys() or len(rows)!=20:
        raise ValueError("inconsistent family inputs")
    results = []
    for name in rows:
        results.extend(run(name,rows[name],memberships[name],a.reps))
    a.output.mkdir(exist_ok=True,parents=True)
    save(a.output/"families.csv",results)
    for source in ("all","email","sms"):
        for method in ("separate","exact","anytime","target"):
            dat = [v for v in results if v["method"]==method and source in ("all",v["source"])]
            print(source,method,*[round(mean(d[key] for d in dat),6)
                for key in ("union","initial","distinct","charged","charged_exact","union_bound")],
                max(r["union_bound"] for r in dat),sum(r["wrong"] for r in dat))


if __name__=="__main__":
    main()
