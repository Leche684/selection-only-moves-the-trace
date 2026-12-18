"""What can report totals force about errors within strata?

CLI inputs contain report counts only. No rejected labels or matching IDs.
Fractions are exact. The optimization is over real conditional risks, with
no further pairing or integer constraints. All bounds apply to finite tables,
but the attaining real-valued rates need not have integer error counts.
"""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path


def populations(cells):
    counts = list(cells)
    if any(len(row)!=2 or any(type(v) is not int or v<0 for v in row) for row in counts):
        raise ValueError("expected two nonnegative integer counts per stratum")
    a,b = sum(x for x,y in counts),sum(y for x,y in counts)
    if not min(a,b):
        raise ValueError("each model must have at least one reported prediction")
    return a,b,[(Q(x,a),Q(y,b)) for x,y in counts]


def risk(v):
    if type(v) is int:
        v = v,v
    if len(v)!=2 or any(type(t) is not int for t in v):
        raise ValueError("use integer error counts or a closed interval")
    return v


def lower(cells, err_a, err_b):
    """Exact minimum of max absolute within-overlap differences, given totals."""
    a,b,pairs = populations(cells)
    al,au = risk(err_a)
    bl,bu = risk(err_b)
    if not 0<=al<=au<=a or not 0<=bl<=bu<=b:
        raise ValueError("impossible error totals")
    al,au,bl,bu = Q(al,a),Q(au,a),Q(bl,b),Q(bu,b)
    tv = sum((abs(q-p) for p,q in pairs),Q(0))/2
    # D(t) = sum min(t*p, q). Sweep the slope changes from left to right.
    knots = sorted((q/p,p,q) for p,q in pairs if p and q)
    mass = sum((p for t,p,q in knots),Q(0))
    fixed = Q(0)
    lo = Q(0)
    witness = None
    for t,p,q in knots:
        overlap = fixed+t*mass
        # One sign of the gap must recur somewhere in the common support.
        for loss,direction in ((1-bl+t*au,"B higher"),(bu+t*(1-al),"A higher")):
            val = 1-loss/overlap
            if val>lo:
                lo = val
                witness = (direction,t,overlap)
        mass -= p
        fixed += q
    simple = max(Q(0),bl-au,al-bu)
    at_one = max(Q(0),(simple-tv)/(1-tv)) if tv<1 else Q(0)
    if not 0<=at_one<=lo<=1:
        raise ArithmeticError("inconsistent bounds")
    return dict(min_gap=lo,at_one=at_one,total_variation=tv,witness=witness,
                aggregate_gap=(bl-au,bu-al))


def trace(rows,n):
    """Each row contains #reports A, #reports B, #errors A, #errors B.

    Count each system on the same n inputs and use one public context.
    The mode is the model index. Strata must be common to both observations.
    """
    rows = list(rows)
    if type(n) is not int or n<=0 or any(len(row)!=4 for row in rows):
        raise ValueError("bad batch or error table")
    a,b,pairs = populations([r[:2] for r in rows])
    if sum(max(x,y) for x,y,_,_ in rows)>n or any(
        type(i) is not int or type(j) is not int or
        not (0<=i<=x and 0<=j<=y) for x,y,i,j in rows):
        raise ValueError("unrealizable report counts")
    A,B = sum(i for _,_,i,_ in rows),sum(j for _,_,_,j in rows)
    result = lower([r[:2] for r in rows],A,B)
    rate = Q(B,b)-Q(A,a)
    pooled = Q(a*B-b*A,2*n*(a+b))
    within,shift,gate,maximum = (Q(0),)*4
    for (x,y,i,j),(p,q) in zip(rows,pairs):
        if x+y:
            shift += (q-p)*Q(i+j,x+y)
            within += Q(x*j-y*i,2*n*(x+y))
            gate += Q(abs(x-y),4*n)
        if x*y:
            maximum = max(maximum,abs(Q(j,y)-Q(i,x)))
    residual = abs(Q(1,2)-Q(A+B,a+b))*Q(abs(b-a),4*n)
    factor = Q(2*n*(a+b),a*b)
    if (within*factor+shift!=rate or abs(shift)>result["total_variation"]
        or abs(pooled-within)>gate/2+residual or result["min_gap"]>maximum):
        raise ArithmeticError("inconsistent trace")
    return dict(result,pooled=pooled,within=within,selection=gate,
                correction=residual,normalized_within=within*factor,
                shift=shift,max_gap=maximum)


def count(x):
    if not x.isascii() or not x.isdecimal():
        raise ValueError("use nonnegative decimal integers")
    return int(x)


def interval(s):
    parts = tuple(count(x) for x in s.split(".."))
    return parts*2 if len(parts)==1 else parts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table",type=Path)
    p.add_argument("errors_a",help="old reports with errors, a count or lower..upper")
    p.add_argument("errors_b",help="new reports with errors, a count or lower..upper")
    values = p.parse_args()
    try:
        with values.table.open(encoding="utf-8-sig",newline="") as f:
            rows = csv.reader(f,strict=True)
            if next(rows,None)!=["stratum","a","b"]:
                raise ValueError("expected stratum,a,b")
            records = list(rows)
        if len({r[0] for r in records if len(r)==3 and r[0].strip()})!=len(records):
            raise ValueError("strata require a unique nonempty name and two counts")
        r = lower([(count(x),count(y)) for _,x,y in records],
                  interval(values.errors_a),interval(values.errors_b))
        detail = r["witness"]
        print(json.dumps(dict(
            min_max_gap=str(r["min_gap"]),min_max_gap_points=float(100*r["min_gap"]),
            total_variation=str(r["total_variation"]),bound_at_one=str(r["at_one"]),
            aggregate_gap_B_minus_A=list(map(str,r["aggregate_gap"])),
            witness=None if not detail else dict(direction=detail[0],
                    slope=str(detail[1]),overlap=str(detail[2])),
            scope="Real risks on common strata. A zero lower bound does not establish equality."
        ),indent=2))
    except (ValueError, OSError, csv.Error) as e:
        p.error(str(e))


if __name__=="__main__":
    main()
