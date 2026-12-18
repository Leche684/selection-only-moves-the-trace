"""Two additional public numeric datasets reserved for the exact order check."""
from .train import predict
from collections import Counter,defaultdict
import argparse
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile
import numpy as np
from .run import save

SPECS = {
    "phishing": ("327/phishing+websites", "Training Dataset.arff", 30, "-1",
       "514f582cb44cba17251baf1d59f64cddff16efa2b644d091ce8d2a1e8d492940"),
    "magic": ("159/magic+gamma+telescope", "magic04.data", 10, "g",
       "252e0a78333c108d0ea54537b61154aa781e95a15675e65ddf9b76993617191d"),
}


def raw(root,name,download):
    path,key,d,pos,digest = SPECS[name]
    file = root/(path.split("/")[0]+".zip")
    if not file.exists() and download:
        with urllib.request.urlopen("https://archive.ics.uci.edu/static/public/"+path+".zip",timeout=100) as src:
            body = src.read()
        if hashlib.sha256(body).hexdigest()!=digest:
            raise ValueError("unexpected source file")
        root.mkdir(parents=True,exist_ok=True)
        file.write_bytes(body)
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("wrong archive")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        rows = z.read(key).decode("ascii").splitlines()
    if name=="phishing":
        start = next(i for i,s in enumerate(rows) if s.strip().lower()=="@data")+1
        rows = rows[start:]
    count,groups = 0,defaultdict(set)
    for row in rows:
        if not row.strip():
            continue
        items = row.strip().split(",")
        if len(items)!=d+1 or items[-1] not in (["-1","1"] if name=="phishing" else ["g","h"]):
            raise ValueError("invalid row in "+name)
        groups[",".join(repr(float(v)) for v in items[:-1])].add(int(items[-1]==pos))
        count += 1
    kept = [(k,next(iter(v))) for k,v in groups.items() if len(v)==1]
    summary = dict(raw=count,unique_vectors=len(groups),conflicting=len(groups)-len(kept),retained=len(kept))
    return kept,summary


def build(root,download):
    panels,overlap,steps = [],[],{}
    for name in SPECS:
        kept,details = raw(root,name,download)
        steps[name] = details
        print(name,details,flush=True)
        x = np.array([[float(v) for v in k.split(",")] for k,_ in kept])
        y = np.array([v for k,v in kept])
        if not np.isfinite(x).all():
            raise ArithmeticError("non-finite input")
        for seed in range(10):
            ix = np.array([int.from_bytes(hashlib.sha256((str(seed)+"/"+k).encode()).digest()[:8],
                                          "big")<(1<<64)*3//5 for k,z in kept])
            X = np.clip((x-x[ix].mean(axis=0))/np.maximum(x[ix].std(axis=0),1e-8),-5,5)
            gold = y[~ix]
            prob = predict(X[ix],y[ix],X[~ix],0,seed)
            baseline = prob>=.5
            membership = np.zeros(gold.shape,dtype=np.int64)
            index = 0
            for model,score in [("logistic",prob),("mlp",predict(X[ix],y[ix],X[~ix],32,seed))]:
                for threshold in (20,35,50,65,80):
                    if threshold==50 and model=="logistic":
                        continue
                    candidate = score>=threshold/100
                    if not candidate.any() or not baseline.any():
                        raise ValueError("unusable comparison "+str((name,seed,model,threshold)))
                    added = candidate & ~baseline
                    membership += added.astype(np.int64)*(1<<index)
                    index += 1
                    panels.append(dict(source=name,seed=seed,model=model,threshold=threshold,
                               train=int(ix.sum()),n=len(gold),a=int(baseline.sum()),b=int(candidate.sum()),
                               t=int(gold[baseline].sum()),h=int(gold[baseline & candidate].sum()),
                               m=int(added.sum()),k=int(gold[added].sum()),
                               err_a=int(sum(gold!=baseline)),err_b=int(sum(gold!=candidate))))
            total = Counter(int(m) for m in membership if m)
            hits = Counter(int(m) for m,z in zip(membership,gold) if m and z)
            for mask in sorted(total):
                overlap.append(dict(source=name,seed=seed,mask=mask,m=total[mask],k=hits[mask]))
    return panels,overlap,steps


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--download",action="store_true")
    a = p.parse_args()
    panels,overlap,steps = build(a.input,a.download)
    a.output.mkdir(exist_ok=True,parents=True)
    save(a.output/"alerts.csv",panels)
    save(a.output/"overlap.csv",overlap)
    (a.output/"retained.json").write_text(json.dumps(steps,indent=2)+"\n")


if __name__=="__main__":
    main()
