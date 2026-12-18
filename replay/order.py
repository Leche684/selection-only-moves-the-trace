"""Retrospective certificate lengths and exact-only order heuristics."""
import argparse
import hashlib
from pathlib import Path
from random import Random
from statistics import mean
from audit.alerts import Alerts
from audit.family import Family
from audit.floor import minimum
from .run import save
from .family import group


def evaluate(name,rows,membership,reps):
    tables = [Alerts(*(int(r[key]) for key in Alerts._fields)).validate() for r in rows]
    family = Family(tables)
    order = sorted(range(len(rows)),key=lambda i:(rows[i]["model"],
                int(rows[i]["threshold"])*(-1 if rows[i]["model"]=="logistic" else 1)))
    cells = [tuple(int(x[t]) for t in ("mask","m","k")) for x in membership]
    (neg,neg_chain),(pos,pos_chain) = minimum(family.cors,cells,order)
    masks,labels = [],[]
    for mask,m,k in cells:
        masks.extend([mask]*m)
        labels.extend([1]*k+[0]*(m-k))
    truth = [c.exact(c.m,int(r["k"])) for c,r in zip(family.cors,rows)]
    samples = dict(uniform=[],initial=[],live=[])
    rng = Random(int.from_bytes(hashlib.sha256(("family-v1/"+"/".join(name)).encode()).digest(),"big"))
    for _ in range(reps):
        perm = list(range(len(masks)))
        rng.shuffle(perm)
        for method,values in samples.items():
            flag,_,size,_ = family.run(perm,masks,labels.__getitem__,method)
            if size<neg+pos or flag!=truth:
                raise ArithmeticError("nonexact verdict or invalid floor")
            values.append(size)
    path = lambda chain: " ".join(str(order[i]) for i in chain)
    return dict(source=name[0],seed=name[1],neg=neg,pos=pos,floor=neg+pos,
                path0=path(neg_chain),path1=path(pos_chain),reps=reps,
                **{k:round(float(mean(v)),8) for k,v in samples.items()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--reps",type=int,default=500)
    a = p.parse_args()
    tables = group(a.root/"alerts.csv")
    membership = group(a.root/"overlap.csv")
    out = [evaluate(k,tables[k],membership[k],a.reps) for k in tables]
    a.output.mkdir(exist_ok=True,parents=True)
    save(a.output/"order.csv",out)
    for s in ["all"]+sorted({r["source"] for r in out}):
        rows = [r for r in out if s in ("all",r["source"])]
        avg = {k:mean(r[k] for r in rows) for k in ("floor","uniform","initial","live")}
        print(s, {k:round(v,5) for k,v in avg.items()})
        for k in ("initial","live"):
            counts = [sum(cmp(r[k],r["uniform"]) for r in rows) for cmp in
                      (lambda x,y:x<y, lambda x,y:x==y, lambda x,y:x>y)]
            gain = 1-avg[k]/avg["uniform"] if avg["uniform"] else 0
            print(k, "win/tie/loss",counts,"relative saving",round(gain,6))


if __name__=="__main__":
    main()
