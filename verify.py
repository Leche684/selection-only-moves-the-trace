#!/usr/bin/env python3
"""Recheck this edition offline, without writing to the checkout."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT/"results"


def run(*args,node=False):
    cmd = ["node"] if node else [sys.executable,"-B"]
    print("Checking",str(args[0] if args[0]!="-m" else args[1]),flush=True)
    result = subprocess.run(cmd+list(map(str,args)),cwd=ROOT,stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT,text=True)
    if result.returncode:
        print(result.stdout)
        raise SystemExit(result.returncode)
    return result.stdout


def tables(base,names):
    for name in names:
        a,b = RESULTS/name,base/name
        if a.read_bytes()!=b.read_bytes():
            raise RuntimeError("replay mismatch for "+name)
    print("  Matched",len(names),"stored file(s)",flush=True)


def rows(p):
    with p.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def check_source():
    m = ROOT/"SHA256SUMS"
    if m.is_file():
        count = 0
        for line in m.read_text().splitlines():
            digest,name = line.split("  ",1)
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
                raise ValueError("edition checksum mismatch in "+name)
            count += 1
        print("Checked",count,"files against SHA256SUMS",flush=True)
    from replay.optimize import key
    from audit.alerts import Alerts
    for head in [RESULTS,RESULTS/"holdout"]:
        alerts = rows(head/"alerts.csv")
        patterns = rows(head/"overlap.csv")
        if len(alerts)!=180:
            raise ArithmeticError("missing candidate")
        by = Counter()
        true = Counter()
        for r in patterns:
            for i in range(9):
                if (1<<i)&int(r["mask"]):
                    group = r["source"],r["seed"],i
                    by[group] += int(r["m"])
                    true[group] += int(r["k"])
        expected = set()
        for i,r in enumerate(alerts):
            group = r["source"],r["seed"],i%9
            t = Alerts(*(int(r[k]) for k in Alerts._fields)).validate()
            if (by[group],true[group])!=(t.m,int(r["k"])):
                raise ArithmeticError("candidate membership mismatch")
            if t.gaps(true[group])[0]!=Q(int(r["err_b"])-int(r["err_a"]),t.n):
                raise ArithmeticError("full error identity failed")
            c = t.corridor()
            if c.exact(0,0) is None:
                expected.update(key(c,obj)+".json" for obj in ("uniform","minimax"))
        if head==RESULTS and (len(expected)!=132 or
                {x.name for x in (head/"policies").glob("*.json")}!=expected):
            raise ArithmeticError("policy file set mismatch")


def check_report():
    a = rows(RESULTS/"alert_audits.csv")[:180]
    if (sum(abs(int(r["truth"])) for r in a),sum(int(r["fixed"]) for r in a),
        sum(int(r["rect"])-int(r["joint"]) for r in a))!=(27,105,21):
        raise ArithmeticError("fixed-table results")
    for path in (RESULTS,RESULTS/"holdout"):
        o = rows(path/"order.csv")
        if len(o)!=20 or any(int(v["reps"])!=500 for v in o):
            raise ArithmeticError("coverage of family analysis")
        for name in sorted({v["source"] for v in o}):
            subset = [v for v in o if v["source"]==name]
            savings = 1-sum(Q(v["live"]) for v in subset)/sum(Q(v["uniform"]) for v in subset)
            wins = sum(Q(v["live"])<Q(v["uniform"]) for v in subset)
            print(" ",name, "live vs random",f"{float(savings):.2%}",wins,"wins in",len(subset))
            if path!=RESULTS and (len(subset)!=10 or savings<=Q(1,20) or wins<8):
                raise ArithmeticError("additional dataset criterion")
    observed = [r for r in rows(RESULTS/"families.csv") if r["method"]=="exact"]
    for z,w in zip(observed,rows(RESULTS/"order.csv")):
        if (z["source"],z["seed"],Q(z["distinct"]))!=(w["source"],w["seed"],Q(w["uniform"])):
            raise ArithmeticError("common random order mismatch")


def main():
    if not __debug__ or sys.version_info<(3,9):
        raise SystemExit("Use Python 3.9+ without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--quick",action="store_true",help="omit full replays, retain unit and manuscript checks")
    p.add_argument("--cpp",action="store_true",help="also build the original C++17 interval suite")
    p.add_argument("--web",action="store_true",help="also test the embedded JS with Node")
    p.add_argument("--inputs",type=Path,help="also rebuild the aggregates from local pinned source files")
    a = p.parse_args()
    check_source()
    print(run("-m","unittest","discover","-s","tests").strip(),flush=True)
    if a.web:
        print(run("tests/check_page.js",node=True).strip(),flush=True)
    print(run("manuscript/reproduce.py",*(() if a.cpp else ("--python-only",))).strip().splitlines()[-1])
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        if a.inputs:
            source = a.inputs.resolve()
            run("-m","replay.prepare",source,dest)
            run("-m","replay.groups",source,dest/"groups.csv")
            run("-m","replay.train",source,dest/"alerts.csv","--overlap",dest/"overlap.csv")
            run("-m","replay.holdout",source,dest/"holdout")
            tables(dest,["panels.csv","alignment.csv","groups.csv","alerts.csv","overlap.csv",
                         "holdout/alerts.csv","holdout/overlap.csv","holdout/retained.json"])
            print(run("-m","replay.check_mix").strip(),flush=True)
        if not a.quick:
            calls = [("run",[RESULTS/"panels.csv"],["gates.csv","costs.csv","sampling.csv","summary.json"]),
                     ("trace",[RESULTS],["trace.csv"]),
                     ("alerts",[RESULTS/"alerts.csv"],["alert_summary.json","alert_audits.csv"]),
                     ("optimize",[RESULTS/"alerts.csv",RESULTS/"policies"],["optimized.csv"]),
                     ("compare",[RESULTS/"alerts.csv",RESULTS/"policies"],["profiles.csv"]),
                     ("calibrate",[RESULTS],["calibrated.csv"]),
                     ("family",[RESULTS],["families.csv"]),
                     ("order",[RESULTS],["order.csv"])]
            for name,inputs,files in calls:
                run("-m","replay."+name,*inputs,dest)
                tables(dest,files)
            run("-m","replay.order",RESULTS/"holdout",dest/"holdout")
            tables(dest,["holdout/order.csv"])
            print(run("tests/check_queues.py").strip(),flush=True)
    check_report()
    print("All requested checks passed.",flush=True)


if __name__=="__main__":
    main()
