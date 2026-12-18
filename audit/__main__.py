"""Local audit CLI. No network, no extra packages."""
import argparse
import csv
import hashlib
import json
from fractions import Fraction as Q
from pathlib import Path
import random
import sys
from . import core
from .alerts import Alerts, counts_from_rows, Sequential
from .certify import certify, decode, states

PAIR = ("id","a","b","ga","gb","truth")
FLAGS = ("id","ga","gb","truth")
NAMES = {0:"reversal excluded at this margin",None:"unresolved",
         1:"B looks better on reports but is worse on the full batch",
         -1:"A looks better on reports but is worse on the full batch"}


def digest(obj):
    return hashlib.sha256(json.dumps(obj,separators=(",",":"),sort_keys=True).encode()).hexdigest()


def load(path,fields):
    with path.open(encoding="utf-8-sig",newline="") as f:
        raw = csv.reader(f,strict=True)
        if tuple(next(raw,()))!=fields:
            raise ValueError("expected header "+",".join(fields))
        for i,row in enumerate(raw,2):
            if len(row)!=len(fields):
                raise ValueError("bad CSV width at row "+str(i))
            if any(s!=s.strip() or any(ord(v)<32 for v in s) for s in row):
                raise ValueError("unexpected control or edge whitespace at row "+str(i))
            yield row


def flag(s):
    if s not in ("0","1"):
        raise ValueError("each prediction flag must be the digit 0 or 1")
    return int(s)


def data(path,binary):
    with path.open(encoding="utf-8-sig",newline="") as f:
        header = tuple(next(csv.reader(f),()))
    if header==FLAGS:
        rows = [(uid,flag(x),flag(y),truth) for uid,x,y,truth in load(path,FLAGS)]
        head,new = counts_from_rows(rows)
        return "alerts",head,rows,{"new":new}
    if header!=PAIR:
        raise ValueError("expected id,ga,gb,truth or id,a,b,ga,gb,truth")
    rows = [core.Row(uid,a,b,flag(x),flag(y),truth) for uid,a,b,x,y,truth in load(path,PAIR)]
    head,groups = core.split(rows,binary)
    return "paired",head,rows,{g:[row.id for row in v] for g,v in groups.items()}


def counts(head,margin,reviewed=0,hits=0):
    cor = head.corridor(margin)
    value = cor.exact(reviewed,hits)
    high = hits+head.m-reviewed
    top,bottom = head.gaps(hits),head.gaps(high)
    return dict(problem="alerts",status=NAMES[value],margin=str(margin),
                reviewed=reviewed,hits=hits,remaining=head.m-reviewed,
                feasible_hits=[hits,high],reversal_hits=[cor.lo,cor.hi] if cor.direction else [],
                if_reversed=NAMES[cor.direction] if cor.direction else None,
                approximate_intervals={k:[float(l),float(h)] for k,l,h in
                                       zip(("full","reported"),bottom,top)})


def describe(head,g,binary,margin,budget):
    sizes = {k:len(v) for k,v in g.items()}
    result = core.summary(head,core.verdict(head,core.full_region(sizes,binary),margin))
    result.update(problem="paired",margin=str(margin),batch=head.n,coverage=[head.na,head.nb],
                  relevant_unknown=sizes,remaining=sum(sizes.values()))
    if budget is not None:
        result["minimax_width_counts"] = core.allocation(head,sizes,budget,binary)
    return result


def proportional(sizes):
    out,used,total = [],dict.fromkeys(sizes,0),sum(sizes.values())
    for i in range(1,total+1):
        k = max((k for k in sizes if used[k]<sizes[k]),key=lambda k:i*sizes[k]-total*used[k])
        used[k] += 1
        out.append(k)
    return out


def plan(args,mode,head,rows,groups,margin):
    rng = random.SystemRandom()
    method = args.method
    size = {g:len(v) for g,v in groups.items()}
    for ids in groups.values():
        rng.shuffle(ids)
    budget = sum(size.values()) if args.budget is None else args.budget
    if not 0<args.alpha<1:
        raise ValueError("alpha must be in (0,1)")
    if mode=="alerts":
        if method=="target" and head.m>2000:
            raise ValueError("quadratic targeted design limited to 2,000 new alerts here, use exact or anytime")
        order = ["new"]*min(head.m,budget)
        scheduled = head.corridor(margin)
        if scheduled.exact(0,0) is not None:
            order = []
    elif method not in ("exact","anytime"):
        raise ValueError("paired audits use exact or anytime")
    elif args.order=="proportional" or (args.order=="auto" and method=="anytime"):
        order = proportional(size)[:budget]
    elif size.keys()<={"E01","D00","D01"}:
        order = core.legacy_schedule(head,size)[:budget]
    else:
        alloc = core.allocation(head,size,budget,args.binary)
        order = proportional(alloc)
    ids = [groups[key].pop() for key in order]
    if any(uid.startswith(("=","+","-","@","＝","＋","－","＠")) for uid in ids):
        raise ValueError("unsafe spreadsheet ID, replace with opaque alphanumeric IDs")
    doc = dict(version=1,mode=mode,binary=args.binary,batch_hash=digest(rows),order=ids,
               method=method,group=order,margin=str(margin),alpha=str(args.alpha))
    if method=="optimized":
        if not args.policy:
            raise ValueError("supply --policy from audit.design")
        cert = json.loads(args.policy.read_text(encoding="utf-8"))
        if decode(cert)!=scheduled or Q(cert["risk"])!=args.alpha:
            raise ValueError("policy does not match the interval or risk")
        mix = certify(cert)["keep"]
        doc.update(policy=cert,active=rng.randrange(mix.denominator)<mix.numerator,
                   coins=[rng.getrandbits(cert["bits"]) for _ in range(head.m)])
    elif args.policy:
        raise ValueError("--policy requires --method optimized")
    folder = args.directory
    folder.mkdir(parents=True,exist_ok=False)
    with (folder/"plan.json").open("x",encoding="utf-8") as f:
        json.dump(doc,f,indent=2)
        f.write("\n")
    with (folder/"queue.csv").open("x",encoding="utf-8",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["id","truth"])
        w.writerows((uid,"") for uid in ids)
    return dict(requested=len(ids),mode=mode,method=method,plan_sha256=digest(doc),
                next="Save the hash. Fill queue.csv in order. Keep the batch and plan unchanged.")


def check(args):
    doc = json.loads((args.directory/"plan.json").read_text(encoding="utf-8"))
    if doc["version"]!=1 or (args.hash is not None and digest(doc)!=args.hash):
        raise ValueError("plan hash or version mismatch")
    binary = doc["binary"]
    mode,head,rows,groups = data(args.batch,binary)
    if mode!=doc["mode"] or digest(rows)!=doc["batch_hash"]:
        raise ValueError("input batch changed")
    mapping = {u:k for k,v in groups.items() for u in v}
    if len(set(doc["order"]))!=len(doc["order"]) or doc["group"]!=[mapping[u] for u in doc["order"]]:
        raise ValueError("invalid assignment")
    results = list(load(args.directory/"queue.csv",("id","truth")))
    if [u for u,y in results]!=doc["order"]:
        raise ValueError("edited, reordered or omitted IDs")
    labels = {u:y for u,y in results if y}
    if doc["order"][:len(labels)]!=list(labels):
        raise ValueError("outcomes must form a complete prefix without gaps")
    alpha,margin,method = Q(doc["alpha"]),Q(doc["margin"]),doc["method"]
    info = dict(reviewed=len(labels),method=method,plan_sha256=digest(doc),risk=str(alpha) if method!="exact" else "0")
    if mode=="alerts":
        if set(labels.values())-{"0","1"}:
            raise ValueError("new alert labels must be 0 or 1")
        cor = head.corridor(margin)
        if method=="target":
            seq = Sequential(cor,alpha)
        elif method=="optimized":
            cert = doc["policy"]
            if decode(cert)!=cor or Q(cert["risk"])!=alpha:
                raise ValueError("wrong policy")
            certify(cert)
            table = dict(zip(states(cor),cert["policy"]))
        elif method not in ("exact","anytime"):
            raise ValueError("unknown audit method")
        j = 0
        for n in range(len(labels)+1):
            if n:
                j += int(labels[doc["order"][n-1]])
            val = cor.exact(n,j)
            if method=="target":
                val = seq.at(n,j)
            elif method=="anytime":
                val = cor.decision(*core.hyper_interval(head.m,n,j,alpha))
            elif method=="optimized" and n<head.m:
                if not doc["active"]:
                    val = None
                elif val is None:
                    a,b = table[n,j]
                    coin = doc["coins"][n]
                    val = 0 if coin<a else cor.direction if coin<b else None
            if val is not None:
                break
        return dict(info,decision=NAMES[val],used=n,ignored_after_first_stop=len(labels)-n,
                    deterministic_at_stop=counts(head,margin,n,j))
    if method not in ("exact","anytime"):
        raise ValueError("bad paired method")
    filled = [r._replace(truth=labels.get(r.id,r.truth)) for r in rows]
    now,left = core.split(filled,binary)
    info["deterministic"] = describe(now,left,binary,margin,None)
    if method=="anytime":
        sizes = {g:len(v) for g,v in groups.items()}
        observed = {g:[0]*(2 if g[0]=="E" else 3) for g in sizes}
        for row in filled:
            if row.id in labels:
                observed[row.key][row.category()] += 1
        try:
            boxes = core.confidence_region(sizes,observed,alpha,binary)
        except ValueError as err:
            if str(err)!="empty count region":
                raise
            info["warning"] = "empty confidence intersection, use deterministic bounds"
        else:
            info["simultaneous"] = core.summary(head,core.verdict(head,boxes,margin))
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    ag = sub.add_parser("counts",help="use aggregate N a b t h m without item identifiers")
    for k in Alerts._fields:
        ag.add_argument(k,type=int)
    ag.add_argument("--reviewed",type=int,default=0)
    ag.add_argument("--hits",type=int,default=0)
    ag.add_argument("--margin",type=Q,default=Q(1,200))
    for name in ("inspect","plan","check"):
        c = sub.add_parser(name)
        c.add_argument("batch",type=Path)
        if name!="inspect":
            c.add_argument("directory",type=Path)
        if name!="check":
            c.add_argument("--margin",type=Q)
            c.add_argument("--binary",action="store_true")
            c.add_argument("--budget",type=int)
        if name=="plan":
            c.add_argument("--method",choices=("exact","anytime","target","optimized"),default="exact")
            c.add_argument("--order",choices=("auto","width","proportional"),default="auto")
            c.add_argument("--alpha",type=Q,default=Q(1,20))
            c.add_argument("--policy",type=Path)
        if name=="check":
            c.add_argument("--hash",help="plan digest printed when the queue was created")
    args = p.parse_args()
    try:
        if args.cmd=="check":
            answer = check(args)
        elif args.cmd=="counts":
            head = Alerts(*(getattr(args,k) for k in Alerts._fields))
            answer = counts(head,args.margin,args.reviewed,args.hits)
        else:
            mode,head,rows,g = data(args.batch,args.binary)
            if args.budget is not None and args.budget<0:
                raise ValueError("invalid budget")
            margin = args.margin if args.margin is not None else Q(1,200 if mode=="alerts" else 100)
            if not 0<=margin<1:
                raise ValueError("invalid margin")
            if args.cmd=="plan":
                answer = plan(args,mode,head,rows,g,margin)
            elif mode=="alerts":
                answer = counts(head,margin)
            else:
                answer = describe(head,g,args.binary,margin,args.budget)
        print(json.dumps(answer,indent=2))
    except (ValueError,KeyError,OSError,IndexError,ZeroDivisionError,csv.Error) as e:
        p.error(str(e))


if __name__=="__main__":
    main()
