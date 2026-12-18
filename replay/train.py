"""Optional CPU rebuild of the binary alert panels. No raw messages are saved."""
import os
for thread_var in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS",
                   "VECLIB_MAXIMUM_THREADS","BLIS_NUM_THREADS"):
    os.environ[thread_var] = "1"

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
from pathlib import Path
import re
import urllib.request
import zipfile
import numpy as np
from scipy.sparse import csr_matrix

RAW = {
    "sms": ("228/sms+spam+collection", "1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3"),
    "email": ("94/spambase", "813ac1df8effac70463c09c9c4b11e8803eefcab54771af66150852bcdcd1636"),
}


def source(root,name,download):
    rel,digest = RAW[name]
    path = root/(rel.split("/")[0]+".zip")
    if not path.exists() and download:
        path.parent.mkdir(exist_ok=True,parents=True)
        with urllib.request.urlopen("https://archive.ics.uci.edu/static/public/"+rel+".zip",
                                    timeout=90) as f:
            data = f.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("download checksum mismatch")
        path.write_bytes(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("file checksum mismatch")
    groups = defaultdict(set)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if name=="sms":
            raw = z.read("SMSSpamCollection").decode("utf-8").split("\n")
            for line in raw:
                if not line.strip():
                    continue
                label,text = line.split("\t",1)
                if label not in {"ham","spam"}:
                    raise ValueError("SMS label")
                groups[" ".join(text.lower().split())].add(int(label=="spam"))
        else:
            raw = z.read("spambase.data").decode("ascii").splitlines()
            for line in raw:
                if not line:
                    continue
                vals = line.split(",")
                if len(vals)!=58 or vals[-1] not in {"0","1"}:
                    raise ValueError("Spambase schema")
                key = ",".join(repr(float(x)) for x in vals[:-1])
                groups[key].add(int(vals[-1]))
    kept = [(k,next(iter(v))) for k,v in groups.items() if len(v)==1]
    print(name,"input",sum(bool(x.strip()) for x in raw),"distinct",len(groups),
          "conflicting",len(groups)-len(kept),"retained",len(kept),flush=True)
    return kept


def inputs(name,rows,seed):
    cut = (1<<64)*3//5
    train = np.array([int.from_bytes(hashlib.sha256((str(seed)+"/"+key).encode()).digest()[:8],"big")<cut
                      for key,_ in rows],dtype=bool)
    labels = np.array([y for key,y in rows],dtype=float)
    if name=="sms":
        def features(text):
            tokens = re.findall(r"\w+",text)
            return Counter(tokens+[a+" "+b for a,b in zip(tokens,tokens[1:])])
        docs = [features(key) for key,_ in rows]
        df = Counter()
        for ok,doc in zip(train,docs):
            if ok:
                df.update(doc.keys())
        vocab = sorted(df,key=lambda w:(-df[w],w))[:2048]
        lookup = {w:i for i,w in enumerate(vocab)}
        idf = np.log((1+sum(train))/(1+np.array([df[w] for w in vocab])))+1
        ix,jx,vs = [],[],[]
        for i,doc in enumerate(docs):
            for word,count in doc.items():
                if word in lookup:
                    j = lookup[word]
                    ix.append(i)
                    jx.append(j)
                    vs.append((1+np.log(count))*idf[j])
        x = csr_matrix((vs,(ix,jx)),shape=(len(rows),len(vocab)))
        norm = np.sqrt(np.asarray(x.multiply(x).sum(axis=1)).reshape(-1))
        x = x.multiply(1/np.maximum(norm,1)[:,None]).tocsr()
    else:
        x = np.log1p(np.array([[float(s) for s in key.split(",")] for key,y in rows]))
        x = np.clip((x-x[train].mean(axis=0))/np.maximum(x[train].std(axis=0),1e-8),-5,5)
    return x[train],labels[train],x[~train],labels[~train].astype(int)


def sigmoid(z):
    return 1/(1+np.exp(-np.clip(z,-60,60)))


def predict(x,y,t,hidden,seed):
    """Full-batch Adam, mean binary log loss, no validation feedback."""
    rng = np.random.default_rng(1701+seed)
    width = x.shape[1]
    params = [rng.normal(0,np.sqrt(2/width),size=(width,hidden)),np.zeros(hidden),
              rng.normal(0,np.sqrt(1/hidden),size=hidden),np.zeros(1)] if hidden else [
              np.zeros(width),np.zeros(1)]
    rate,steps = ((0.015,90) if hidden else (0.08,180))
    def forward(v):
        a,b = params[:2]
        if hidden:
            h = np.maximum(v@a+b,0)
            return sigmoid(h@params[2]+params[3]),h
        return sigmoid(v@a+b),None
    first,second = [[np.zeros_like(w) for w in params] for _ in range(2)]
    for i in range(1,steps+1):
        prob,h = forward(x)
        delta = (prob-y)/len(y)
        if hidden:
            dh = delta[:,None]*params[2]*(h>0)
            grads = [x.T@dh,dh.sum(axis=0),h.T@delta,delta.sum()]
        else:
            grads = [x.T@delta,delta.sum()]
        for j,(w,g) in enumerate(zip(params,grads)):
            first[j] = .9*first[j]+.1*g
            second[j] = .999*second[j]+.001*g*g
            w -= rate*(first[j]/(1-.9**i))/(np.sqrt(second[j]/(1-.999**i))+1e-8)
    return forward(t)[0]


def generate(root,download,overlap=None):
    for name in RAW:
        data = source(root,name,download)
        for seed in range(10):
            x,y,t,gold = inputs(name,data,seed)
            prob = predict(x,y,t,0,seed)
            baseline = prob>=.5
            membership = np.zeros(gold.shape,dtype=np.int64)
            index = 0
            for model,score in [("logistic",prob),("mlp",predict(x,y,t,32,seed))]:
                for threshold in (20,35,50,65,80):
                    if threshold==50 and model=="logistic":
                        continue
                    candidate = score>=threshold/100
                    added = candidate & ~baseline
                    if overlap is not None:
                        membership += added.astype(np.int64)*(1<<index)
                        index += 1
                    # k and the two error counts are held back from the audit.
                    yield dict(source=name,seed=seed,model=model,threshold=threshold,
                               train=len(y),n=len(gold),a=int(baseline.sum()),b=int(candidate.sum()),
                               t=int(gold[baseline].sum()),h=int(gold[baseline & candidate].sum()),
                               m=int(added.sum()),k=int(gold[added].sum()),
                               err_a=int(sum(gold!=baseline)),err_b=int(sum(gold!=candidate)))
            if overlap is not None:
                total = Counter(int(m) for m in membership if m)
                hits = Counter(int(m) for m,z in zip(membership,gold) if m and z)
                for mask in sorted(total):
                    overlap.append(dict(source=name,seed=seed,mask=mask,m=total[mask],k=hits[mask]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--download",action="store_true")
    p.add_argument("--overlap",type=Path,help="optional membership pattern totals")
    args = p.parse_args()
    overlap = [] if args.overlap else None
    rows = list(generate(args.input,args.download,overlap))
    if args.overlap:
        from .run import save
        args.overlap.parent.mkdir(exist_ok=True,parents=True)
        save(args.overlap,overlap)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),"panels")


if __name__=="__main__":
    main()
