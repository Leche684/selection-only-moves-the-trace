"""Exact checks for the empirical paired decomposition and report-only bounds."""
import argparse
import csv
from fractions import Fraction as Q
from pathlib import Path
from collections import defaultdict
from statistics import mean
from .run import save
from audit.mix import trace


def read(file):
    with file.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def panel(tag,name,gate,n,rows):
    result = trace(rows,n)
    out = dict(design=tag,comparison=name,gate=gate,n=n,
               need_correction=int(abs(result["pooled"]-result["within"])>result["selection"]/2),
               necessary=int(result["min_gap"]>0),simple=int(result["at_one"]>0),
               improves=int(result["min_gap"]>result["at_one"]))
    for k,v in result.items():
        if k=="witness":
            out["slope"] = str(v[1]) if v else ""
        elif k=="aggregate_gap":
            out["gap"] = str(v[0])
        else:
            out[k] = str(v)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    ls = []
    for r in read(args.root/"alerts.csv"):
        n,a,b,t,h,k = (int(r[x]) for x in ("n","a","b","t","h","k"))
        name = "-".join(r[key] for key in ("source","seed","model","threshold"))
        z = panel("alerts_by_truth",name,"positive",n,
                  [(t,h+k,0,0),(a-t,b-h-k,a-t,b-h-k)])
        if Q(z["within"]) or Q(z["max_gap"]) or Q(z["total_variation"])!=abs(Q(z["gap"])):
            raise ArithmeticError("alert identity")
        ls.append(z)
    keys = ("task","a","b","gate")
    base = {tuple(row[k] for k in keys):row for row in read(args.root/"panels.csv")}
    pairs = defaultdict(list)
    for r in read(args.root/"groups.csv"):
        pairs[tuple(r[k] for k in keys)].append(r)
    if pairs.keys()!=base.keys():
        raise ValueError("inconsistent tables")
    pool = defaultdict(list)
    for (task,a,b,g),rows in pairs.items():
        original = base[task,a,b,g]
        if original["status"]!="ok" or [x["agree"] for x in rows]!=["0","1"]:
            raise ValueError("expected the complete replay panels")
        n,na,nb,ra,rb = [int(original[k]) for k in ("n","na","nb","rel_a","rel_b")]
        counts = [tuple(int(x[k]) for k in ("na","nb","ea","eb")) for x in rows]
        if tuple(map(sum,zip(*counts)))!=(na,nb,na-ra,nb-rb) or sum(int(x["n"]) for x in rows)!=n:
            raise ArithmeticError("pair tabulation mismatch")
        if any(max(z[:2])>int(row["n"]) for row,z in zip(rows,counts)):
            raise ArithmeticError("invalid overlap")
        ls.append(panel("agreement",task+"/"+a+"/"+b,g,n,counts))
        pool[a,b,g].append((n,na,nb,na-ra,nb-rb))
    for (a,b,g),rows in pool.items():
        ls.append(panel("task",a+"/"+b,g,sum(r[0] for r in rows),[r[1:] for r in rows]))
    args.output.mkdir(parents=True,exist_ok=True)
    save(args.output/"trace.csv",ls)
    for name,gate in dict.fromkeys((x["design"],x["gate"]) for x in ls):
        sub = [x for x in ls if x["design"]==name and x["gate"]==gate]
        print(name,gate,len(sub),*[sum(r[k] for r in sub)
              for k in ("need_correction","simple","necessary","improves")],
              *[round(float(mean(Q(r[k]) for r in sub)),6) for k in ("min_gap","at_one","max_gap")])


if __name__=="__main__":
    main()
