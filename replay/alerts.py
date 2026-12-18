"""Exact, conditional expected audit sizes. No archived text or ML code needed."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
from statistics import mean, median
from audit.alerts import Alerts,evaluate
from .run import save

MARGINS = (Q(1,200),Q(0),Q(1,100))
RULES = ("separate","exact","sep_any","anytime","target")


def audit(row,margin):
    model = Alerts(*(int(row[k]) for k in Alerts._fields)).validate()
    k = int(row["k"])
    cor = model.corridor(margin)
    f,r = model.gaps(k)
    if f != Q(int(row["err_b"])-int(row["err_a"]),model.n):
        raise ValueError("accuracy mismatch")
    event = 1 if f>margin and r<-margin else -1 if f<-margin and r>margin else 0
    if event!=cor.exact(model.m,k):
        raise ValueError("corridor mismatch")
    f0,r0 = model.gaps(0)
    f1,r1 = model.gaps(model.m)
    rectangle = (f0>margin and r1<-margin) or (r0>margin and f1<-margin)
    out = {key:row[key] for key in ("source","seed","model","threshold")}
    out.update(margin=float(margin),n=model.n,m=model.m,k=k,
               full=round(float(f),8),reported=round(float(r),8),
               L=cor.lo if cor.direction else "",U=cor.hi if cor.direction else "",
               truth=event,rect=int(rectangle),joint=int(bool(cor.direction)),
               fixed=int(cor.exact(0,0) is not None))
    for name in RULES:
        cost,wrong = evaluate(cor,k,name,alerts=model,margin=margin)
        out[name] = round(float(cost),10)
        out[name+"_risk"] = round(float(wrong),12)
    for weak,strong in [("separate","exact"),("sep_any","anytime")]:
        if out[weak]<out[strong]:
            raise AssertionError("joint projection cannot require more labels")
    return out


def summarize(values):
    if not values:
        return dict(n_panels=0)
    out = dict(n_panels=len(values),union=sum(int(r["m"]>0) for r in values),
               reversals=sum(abs(r["truth"]) for r in values),
               b_false_win=sum(int(r["truth"]==1) for r in values),
               a_false_win=sum(int(r["truth"]==-1) for r in values),
               separate_possible=sum(r["rect"] for r in values),
               joint_possible=sum(r["joint"] for r in values),
               zero_cost=sum(r["fixed"] for r in values))
    for k in ("m",)+RULES:
        out[k] = round(mean(r[k] for r in values),8)
        if k!="m":
            out[k+"_risk"] = round(mean(r[k+"_risk"] for r in values),10)
            out[k+"_worst"] = max(r[k+"_risk"] for r in values)
    out["target_fewer"] = sum(int(r["target"]<r["anytime"]) for r in values)
    out["target_more"] = sum(int(r["target"]>r["anytime"]) for r in values)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panels",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    with args.panels.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    eligible = [r for r in rows if min(int(r[k]) for k in ("a","b"))>0]
    details = []
    summaries = {"excluded":len(rows)-len(eligible)}
    for margin in MARGINS:
        vals = [audit(r,margin) for r in eligible]
        details.extend(vals)
        groups = dict(all=vals,need_labels=[r for r in vals if not r["fixed"]],
                      reversed=[r for r in vals if r["truth"]],new_alerts=[r for r in vals if r["m"]>0])
        for field in ("source","model"):
            for val in sorted(set(r[field] for r in vals)):
                groups[val] = [r for r in vals if r[field]==val]
        summaries[str(margin)] = {k:summarize(group) for k,group in groups.items()}
    args.output.mkdir(exist_ok=True,parents=True)
    save(args.output/"alert_audits.csv",details)
    (args.output/"alert_summary.json").write_text(json.dumps(summaries,indent=2)+"\n")
    print("panels",len(rows),"excluded",summaries["excluded"])
    for margin in MARGINS:
        print(margin,summaries[str(margin)]["all"])


if __name__=="__main__":
    main()
