"""One frozen queue across multiple alert candidates. Standard library only."""
import argparse
import csv
from fractions import Fraction as Q
from functools import lru_cache
import json
from pathlib import Path
import random
import re
from .alerts import Alerts,Sequential,separate
from .core import hyper_interval
from .__main__ import NAMES,digest,load


class Family:
    def __init__(self,tables,method="exact",margin=Q(1,200),alpha=Q(1,20)):
        if method not in ("exact","separate","anytime","target") or not tables:
            raise ValueError("bad method or empty family")
        self.tables = tables
        self.cors = [t.corridor(margin) for t in tables]
        self.margin = margin
        self.method = method
        if not 0<alpha<1:
            raise ValueError("family risk must lie in (0,1)")
        # The split and initial unresolved set use the old labels only.
        need = sum(c.exact(0,0) is None for c in self.cors)
        self.alpha = alpha/max(need,1) if method in ("anytime","target") else Q(0)
        if method=="target":
            if any(c.m>2000 and c.exact(0,0) is None for c in self.cors):
                raise ValueError("use exact or anytime for more than 2,000 additions")
            self.targets = [Sequential(c,self.alpha) for c in self.cors]
        self.rule = lru_cache(maxsize=65536)(self._rule)
        self.start = [self.rule(i,0,0) for i in range(len(tables))]
        self.active = sum(1<<i for i,y in enumerate(self.start) if y is None)

    def _rule(self,i,n,j):
        c = self.cors[i]
        if self.method=="separate":
            return separate(self.tables[i],j,j+c.m-n,self.margin)
        if self.method=="target":
            return self.targets[i].at(n,j)
        if self.method=="anytime":
            return c.decision(*hyper_interval(c.m,n,j,self.alpha))
        return c.exact(n,j)

    def run(self,order,masks,lookup,priority="uniform"):
        """lookup is called only on required IDs. Return None for a missing label."""
        active,decisions = self.active,self.start.copy()
        ct = [0]*len(decisions)
        hits = ct.copy()
        next_id,used = None,0
        if priority not in ("uniform","initial","live") or (self.alpha and priority!="uniform"):
            raise ValueError("biased orders are restricted to exact decisions")
        # Keep the original random position as the tie breaker on every re-sort.
        ids = list(reversed(order))
        rank = {uid:i for i,uid in enumerate(ids)}
        previous = None
        while ids and active:
            if previous is None and priority=="initial" or (priority=="live" and active!=previous):
                ids.sort(key=lambda u:(bin(masks[u]&active).count("1"),rank[u]))
            previous = active
            uid = ids.pop()
            needed = active & masks[uid]
            if not needed:
                continue
            y = lookup(uid)
            if y is None:
                next_id = uid
                break
            if y not in (0,1):
                raise ValueError("expected zero or one")
            used += 1
            while needed:
                bit = needed&(-needed)
                i = bit.bit_length()-1
                ct[i] += 1
                hits[i] += y
                val = self.rule(i,ct[i],hits[i])
                if val is not None:
                    decisions[i] = val
                    active ^= bit
                needed ^= bit
        if active and next_id is None:
            raise ValueError("incomplete queue")
        return decisions,ct,used,next_id


def valid(x):
    return re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}",x) is not None


def read_batch(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        fields = tuple(next(csv.reader(f),()))
    candidates = fields[3:]
    if (fields[:3]!=("id","ga","truth") or not candidates or
        len(set(fields))!=len(fields) or not all(valid(k) for k in candidates)):
        raise ValueError("expected id,ga,truth and unique candidate columns")
    records = list(load(path,fields))
    ids = set()
    masks = {}
    a = t = 0
    bs,hs,ms = [[0]*len(candidates) for _ in range(3)]
    for uid,x,y,*flags in records:
        if not valid(uid) or uid in ids:
            raise ValueError("IDs must be unique, short and spreadsheet-safe")
        ids.add(uid)
        if any(v not in ("0","1") for v in [x]+flags) or (
                y not in ("0","1") if x=="1" else y!=""):
            raise ValueError("use binary flags with labels exactly on old alerts")
        a += int(x)
        t += int(y=="1")
        mask = 0
        for i,u in enumerate(flags):
            if u=="0":
                continue
            bs[i] += 1
            hs[i] += int(y=="1")
            if x=="0":
                ms[i] += 1
                mask |= 1<<i
        if mask:
            masks[uid] = mask
    tables = [Alerts(len(ids),a,b,t,h,m).validate() for b,h,m in zip(bs,hs,ms)]
    return candidates,tables,masks,digest([fields,records])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd",required=True)
    for cmd in ("plan","check"):
        sp = sub.add_parser(cmd)
        sp.add_argument("batch",type=Path)
        sp.add_argument("directory",type=Path)
        if cmd=="plan":
            sp.add_argument("--margin",type=Q,default=Q(1,200))
            sp.add_argument("--method",choices=("exact","anytime","target"),default="exact")
            sp.add_argument("--alpha",type=Q,default=Q(1,20))
            sp.add_argument("--priority",choices=("uniform","initial","live"),default="uniform")
        else:
            sp.add_argument("--hash",help="saved plan digest")
    a = p.parse_args()
    try:
        names,tables,masks,source = read_batch(a.batch)
        folder = a.directory
        file = folder/"plan.json"
        decisions = folder/"reviews.csv"
        if a.cmd=="plan":
            order = sorted(masks)
            random.SystemRandom().shuffle(order)
            if a.method!="exact" and a.priority!="uniform":
                raise ValueError("nonuniform orders require --method exact")
            doc = dict(version="family-1",order=order,batch_hash=source,method=a.method,priority=a.priority,
                       alpha=str(a.alpha),margin=str(a.margin))
        else:
            doc = json.loads(file.read_text())
            if a.hash and a.hash!=digest(doc):
                raise ValueError("plan hash mismatch")
        if (doc["version"]!="family-1" or source!=doc["batch_hash"] or
                sorted(masks)!=sorted(doc["order"])):
            raise ValueError("family or plan changed")
        study = Family(tables,doc["method"],Q(doc["margin"]),Q(doc["alpha"]))
        if a.cmd=="plan":
            folder.mkdir(parents=True,exist_ok=False)
            file.write_text(json.dumps(doc,indent=2)+"\n")
            decisions.write_text("id,truth\n")
        labels = list(load(decisions,("id","truth")))
        responses = iter(labels)
        def lookup(uid):
            r = next(responses,None)
            if r is None:
                return None
            if r[0]!=uid or r[1] not in ("0","1"):
                raise ValueError("append only the requested ID and a binary outcome")
            return int(r[1])
        actions,charged,used,pending = study.run(doc["order"],masks,lookup,doc["priority"])
        if used!=len(labels):
            raise ValueError("unexpected reviews after stop")
        report = dict(plan_sha256=digest(doc),method=study.method,priority=doc["priority"],unique_reviews=used,
                      family_risk=doc["alpha"] if study.alpha else "0",
                      individual_risk=str(study.alpha),next_id=pending,
                      comparisons={k:dict(decision=NAMES[v],labels=n)
                                   for k,v,n in zip(names,actions,charged)})
        print(json.dumps(report,indent=2))
    except (OSError,ValueError,IndexError,KeyError,csv.Error,ZeroDivisionError) as e:
        p.error(str(e))


if __name__=="__main__":
    main()
