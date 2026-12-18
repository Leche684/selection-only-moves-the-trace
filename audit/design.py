"""Optional optimizer for the integer checker in certify.py. Requires SciPy."""
import argparse
from fractions import Fraction as Q
import json
from math import comb
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from .alerts import Corridor
from .certify import states, incident, certify


def design(cor,risk=Q(1,20),objective="minimax",bits=26):
    if cor.exact(0,0) is not None or not 0<risk<1:
        raise ValueError("use a nontrivial interval and positive risk")
    if objective not in ("minimax","uniform"):
        raise ValueError("unsupported cost")
    m = cor.m
    at = {key:3*i for i,key in enumerate(states(cor))}
    width = len(at)*3+int(objective=="minimax")
    obj = np.zeros(width)
    aeq,ale = [],[]
    def sparse(entries,rows):
        i,j,x = zip(*entries)
        return coo_matrix((x,(i,j)),shape=(rows,width)).tocsr()
    rhs = np.zeros(len(at))
    rhs[0] = 1
    den = [comb(m,k) for k in range(m+1)]
    for (i,j),z in at.items():
        row = z//3
        aeq.extend((row,z+d,1.) for d in range(3))
        if (i-1,j) in at:
            aeq.append((row,at[i-1,j]+2,-(i-j)/i))
        if (i-1,j-1) in at:
            aeq.append((row,at[i-1,j-1]+2,-j/i))
        ways = comb(i,j)
        for k,mult in incident(m,i,j):
            prob = ways*mult/den[k]
            if prob<1e-11:
                continue  # Optimize approximately. The independent checker omits nothing.
            ale.append((k,z+int(not cor.lo<=k<=cor.hi),prob))
            if objective=="minimax":
                ale.append((m+1+k,z+2,prob))
        if objective=="uniform":
            obj[z+2] = 1/(i+1)
    ub = [float(risk)]*(m+1)
    if objective=="minimax":
        obj[-1] = 1.
        ub.extend([0.]*(m+1))
        ale.extend((m+1+k,width-1,-1.) for k in range(m+1))
    a,b = sparse(ale,len(ub)),sparse(aeq,len(rhs))
    for method,options in [("highs",{"dual_feasibility_tolerance":1e-8,
                                    "primal_feasibility_tolerance":1e-8}),
                           ("highs-ds",{"presolve":False,"simplex_dual_edge_weight_strategy":"devex"}),
                           ("highs-ipm",{})]:
        res = linprog(obj,A_ub=a,b_ub=ub,A_eq=b,b_eq=rhs,method=method,options=options)
        if res.success:
            break
    else:
        raise ArithmeticError(res.message)
    unit = 1<<bits
    policy = []
    for i in at.values():
        v = np.maximum(res.x[i:i+3],0)
        total = sum(v)
        policy.append([round(float(x*unit/total)) for x in np.cumsum(v[:2])] if total>0 else [0,0])
    P = (10**11)*(m+1)
    shadow = [max(0,round(float(-P*z))) for z in res.ineqlin.marginals]
    gamma = shadow[m+1:] if objective=="minimax" else [P//(m+1)]*(m+1)
    cert = dict(interval=list(cor),risk=str(risk),objective=objective,bits=bits,
                gamma=gamma,penalty=shadow[:m+1],policy=policy)
    return cert


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for s in ("m","lo","hi","direction"):
        p.add_argument(s,type=int)
    p.add_argument("file",type=Path)
    p.add_argument("--solver",choices=("auto","direct","columns"),default="auto")
    p.add_argument("--risk",type=Q,default=Q(1,20))
    p.add_argument("--objective",choices=("minimax","uniform"),default="minimax")
    a = p.parse_args()
    if not 0<=a.lo<=a.hi<=a.m or not abs(a.direction)==1:
        raise ValueError("bad set")
    from .columns import design_columns
    solve = design_columns if a.solver=="columns" or (a.solver=="auto" and a.m>=70) else design
    cert = solve(Corridor(a.m,a.lo,a.hi,a.direction),a.risk,a.objective,bits=32)
    vals = certify(cert)
    print({k:float(vals[k]) for k in ("lower","upper","gap","max_risk","keep")})
    with a.file.open("x") as f:
        json.dump(cert,f,separators=(",",":"))
        f.write("\n")


if __name__=="__main__":
    main()
