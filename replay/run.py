"""Deterministic analysis from aggregate panel counts. Standard library only."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from fractions import Fraction as Q
from math import ceil
from pathlib import Path
from random import Random
from statistics import mean, median
from audit.core import (Base, coeff, full_region, legacy_schedule, ranges, verdict,
                        confidence_region, hyper_interval)

KEYS = ("D01", "D00", "E01")
ALL = KEYS + ("E00",)
GATES = ("half", "quarter", "three_quarters", "at90", "half_alt")
PRIMARY = Q(1, 100)
LEVEL = Q(1, 20)
BUDGETS = (10, 25, 50)


def panel_rows(path):
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yield {k: (v if k in ("task", "a", "b", "gate", "status") or not v else int(v))
                   for k,v in row.items()}


def read(row):
    b = Base(*(row[k] for k in Base._fields))
    cats = {g: tuple(row[g+"_"+str(j)] for j in range(3 if g[0]=="D" else 2)) for g in ALL}
    if b.n-b.na != sum(sum(t) for t in cats.values()):
        raise ValueError("inconsistent unknown batch")
    actual = (row["hits_a"]-row["hits_b"], b.nb*row["rel_a"]-b.na*row["rel_b"])
    if update(b,cats)[3:] != actual:
        raise ValueError("paired aggregates inconsistent with direct accuracy counts")
    return b, cats, actual


def update(base, counts):
    f, r = base.f, base.r
    for g, ns in counts.items():
        u, v = coeff(base,g)
        f += sum(a*b for a,b in zip(u,ns))
        r += sum(a*b for a,b in zip(v,ns))
    return base._replace(f=f,r=r)


def direction(base, actual, eps=PRIMARY):
    f,r = actual
    return (1 if f > eps*base.n and r < -eps*base.scale else
            -1 if f < -eps*base.n and r > eps*base.scale else 0)


def decide(v):
    return 1 if v.required[0] else -1 if v.required[1] else None if any(v.possible) else 0


def as_num(n):
    return round(float(n), 8)


def static(row):
    b, cats, actual = read(row)
    known = {k:sum(cats[k]) for k in KEYS}
    v = verdict(b,full_region(known))
    truth = direction(b,actual)
    if decide(v) not in (None, truth) or (truth and not v.possible[int(truth==-1)]):
        raise AssertionError("failed at initial deterministic check")
    ans = dict(task=row["task"],a=row["a"],b=row["b"],gate=row["gate"],
               n=b.n, missing=b.n-b.na,useful=sum(known.values()),
               f_gap=as_num(actual[0]/b.n),r_gap=as_num(actual[1]/b.scale),
               flip=truth,sign=direction(b,actual,Q(0)),
               rect=int(any(v.rectangle)),joint=int(any(v.possible)),
               removed=sum(v.rectangle)-sum(v.possible),
               determined=int(decide(v) is not None),
               forced=int(any(v.required)), raw_blind=known["E01"], gated_blind=known["D00"])
    for name,gs in [("raw",("D01","D00")),("gated",("D01","E01"))]:
        after = update(b,{k:cats[k] for k in gs})
        rem = {k:m for k,m in known.items() if k not in gs}
        grade = verdict(after,full_region(rem))
        if decide(grade) not in (None,truth):
            raise AssertionError("unsafe followup verdict")
        ans[name+"_resolved"] = int(decide(grade) is not None)
        ans[name+"_queries"] = sum(known[k] for k in gs)
    return ans


def req(base, sizes):
    """Required counts for two widths <= 1/10."""
    d,h,e = (sizes[g] for g in KEYS)
    p,q = max(0,d+h-base.n//20),max(0,d+e-base.nb//10)
    return p,q,p+q-min(d,p,q)


def crossing(seq,p,q):
    if p <= 0 and q <= 0:
        return 0
    for i,g in enumerate(seq,1):
        p -= int(g[0] == "D")
        q -= int(g[2] == "1")
        if p <= 0 and q <= 0:
            return i
    raise AssertionError("a complete census must attain the widths")


def proportional(sizes):
    out = []
    used = Counter()
    total = sum(sizes.values())
    for i in range(1,total+1):
        k = max((k for k in KEYS if used[k]<sizes[k]),
                key=lambda k:i*sizes[k]-total*used[k])
        used[k] += 1
        out.append(k)
    return out


def fixed(b,sizes,seq,samples,m):
    ct = Counter(seq[:m])
    counts = {g:tuple(samples[g][:ct[g]].count(j) for j in range(3 if g[0]=="D" else 2))
              for g in KEYS}
    return counts


def reduce_box(b,sizes,counts):
    now = update(b,counts)
    unseen = {g:sizes[g]-sum(counts[g]) for g in sizes}
    return verdict(now,full_region(unseen))


def direct(b, sizes, counts, n, m):
    """Uniform among m units. Invert three binary CSs and intersect with a census box."""
    wins_a = counts["D01"][0]+counts["D00"][0]
    wins_b = counts["D01"][1]+counts["D00"][1]
    extra = counts["D01"][1]+counts["E01"][0]
    (la,ha),(lb,hb),(lz,hz) = [hyper_interval(m,n,x,LEVEL/3) for x in (wins_a,wins_b,extra)]
    v = reduce_box(b,sizes,counts)
    intervals = ((b.f+la-hb,b.f+ha-lb),(b.r-b.na*hz,b.r-b.na*lz))
    ((fl,fh),(rl,rh)) = iv = tuple((max(u,x),min(w,y)) for (u,w),(x,y) in zip(intervals,v.bounds))
    nf,nr = int(PRIMARY*b.n)+1, int(PRIMARY*b.scale)+1
    forced = (fl>=nf and rh<=-nr, fh<=-nf and rl>=nr)
    possible = (v.possible[0] and fh>=nf and rl<=-nr, v.possible[1] and fl<=-nf and rh>=nr)
    if min(fh-fl,rh-rl)<0:
        return v.bounds[:2], decide(v), 1
    return iv, (1 if forced[0] else -1 if forced[1] else None if any(possible) else 0), 0


def statistic(base, iv, dec, actual, fallback=0):
    cover = int(all(l<=x<=h for (l,h),x in zip(iv,actual)))
    wf, wr = [(h-l)/s for (l,h),s in zip(iv,(base.n,base.scale))]
    right = direction(base,actual)
    return (cover,wf,wr,max(wf,wr),int(dec is not None),
            int(dec not in (None,right)), int(dec in (-1,1)), int(dec==right and bool(right)), fallback)


def randomized(row, repetitions):
    b,cats,actual = read(row)
    sizes = {g:sum(cats[g]) for g in KEYS}
    useful, m = sum(sizes.values()), b.n-b.na
    seqs = {"width":legacy_schedule(b,sizes), "proportional":proportional(sizes)}
    limits = {u:min(useful,(m*u+99)//100) for u in BUDGETS}
    p,q,cost = req(b,sizes)
    if cost != crossing(seqs["width"],p,q):
        raise AssertionError("bad width schedule")
    outputs = {(name,u):[] for u in BUDGETS for name in ("width","proportional","uniform","uniform_useful")}
    costs = {name:[] for name in ("uniform","raw","gated","useful")}
    seed = "/".join(("select-v1",row["task"],row["a"],row["b"])).encode()
    rng = Random(int.from_bytes(hashlib.sha256(seed).digest(),"big"))
    order0 = [g for g in ALL for _ in range(sum(cats[g]))]
    items = {g:[j for j,n in enumerate(cats[g]) for _ in range(n)] for g in KEYS}
    for _ in range(repetitions):
        order = order0.copy()
        rng.shuffle(order)
        relevant = [g for g in order if g != "E00"]
        costs["uniform"].append(crossing(order,p,q))
        costs["useful"].append(crossing(relevant,p,q))
        costs["raw"].append(crossing(sorted(order,key=lambda g:g[0]!="D"),p,q))
        costs["gated"].append(crossing(sorted(order,key=lambda g:g[2]!="1"),p,q))
        sample = {g:v.copy() for g,v in items.items()}
        for v in sample.values():
            rng.shuffle(v)
        for u,n in limits.items():
            for name,seq in seqs.items():
                ct = fixed(b,sizes,seq,sample,n)
                try:
                    region = confidence_region(sizes,ct,LEVEL)
                except ValueError as error:
                    if str(error) != "empty count region":
                        raise
                    v = reduce_box(b,sizes,ct)
                    outputs[name,u].append(statistic(b,v.bounds[:2],decide(v),actual,1))
                else:
                    v = verdict(b,region)
                    outputs[name,u].append(statistic(b,v.bounds[:2],decide(v),actual))
            for name,seq,total in [("uniform",order,m),("uniform_useful",relevant,useful)]:
                ct = fixed(b,sizes,seq,sample,n)
                iv,dec,failed = direct(b,sizes,ct,n,total)
                outputs[name,u].append(statistic(b,iv,dec,actual,failed))
    ident = dict(task=row["task"],a=row["a"],b=row["b"])
    result = dict(ident,n=b.n,missing=m,**sizes,optimal=cost,censored=0)
    for k,v in costs.items():
        if min(v)<cost:
            raise AssertionError("someone beat the deterministic bound")
        result[k] = as_num(mean(v))
    report = []
    for (name,u),values in outputs.items():
        tab = dict(ident,arm=name,percent=u,budget=limits[u],reps=repetitions)
        for field,vs in zip(("coverage","wf","wr","maxwidth","determined","wrong","flagged","correct_flip","fallback"),zip(*values)):
            tab[field] = as_num(mean(vs))
        tab["all_looks_cover"] = as_num(mean(min(outputs[name,i][j][0] for i in BUDGETS)
                                           for j in range(repetitions)))
        report.append(tab)
    return result, report


def save(path, rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def tabulate(rows,det,stats,reps):
    out = {"repetitions":reps, "sensitivity":{}, "deterministic":{}, "statistics":{}}
    for gate in GATES:
        s = [r for r in rows if r["gate"]==gate]
        a = [r for r in s if r["status"]=="ok"]
        metrics = [static(r) for r in a]
        vals = dict(panels=len(a),excluded=len(s)-len(a),pairs=sum(r["n"] for r in a),
                    dropped=sum(r["total"]-r["n"] for r in a),
                    tie=as_num(mean((r["tie_a"]+r["tie_b"])/(2*r["n"]) for r in a)))
        for key in ("sign","flip","rect","joint","removed","determined","forced","raw_resolved","gated_resolved"):
            vals[key] = sum(abs(r[key]) for r in metrics)
        vals.update(b_false_win=sum(r["flip"]==1 for r in metrics),
                    a_false_win=sum(r["flip"]==-1 for r in metrics))
        out["sensitivity"][gate] = vals
    for col in ("uniform","raw","gated","useful","optimal"):
        vals = [r[col] for r in det]
        gains = [r[col]-r["optimal"] for r in det]
        out["deterministic"][col] = dict(mean=as_num(mean(vals)),
               mean_extra=as_num(mean(gains)),median_extra=as_num(median(gains)),
               mean_missing_fraction=as_num(mean(r[col]/r["missing"] for r in det)),
               strictly_larger=sum(x>0 for x in gains))
    for arm in ("width","proportional","uniform","uniform_useful"):
        out["statistics"][arm] = {}
        for u in BUDGETS:
            a = [r for r in stats if r["arm"]==arm and r["percent"]==u]
            out["statistics"][arm][u] = {k:as_num(mean(row[k] for row in a)) for k in list(a[0])[5:] if k!="reps"}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panels", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reps", type=int, default=100)
    a = parser.parse_args()
    rows = list(panel_rows(a.panels))
    stat = [static(r) for r in rows if r["status"]=="ok"]
    a.output.mkdir(parents=True,exist_ok=True)
    save(a.output/"gates.csv",stat)
    det, stochastic = [], []
    for row in rows:
        if row["gate"]!="half" or row["status"]!="ok":
            continue
        d,s = randomized(row,a.reps)
        det.append(d)
        stochastic.extend(s)
        if len(det)%10==0:
            print("completed panels",len(det),flush=True)
    save(a.output/"costs.csv",det)
    save(a.output/"sampling.csv",stochastic)
    summary = tabulate(rows,det,stochastic,a.reps)
    (a.output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print("finished",len(det),"panels")


if __name__ == "__main__":
    main()
