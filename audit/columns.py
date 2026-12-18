"""Optional alternative LP solver. Columns are complete deterministic rules.

A master LP mixes them. Each new column is a best response to the latest
dual costs and error prices. Compress the final mixture by prefix occupancy.
Independent verification remains integer-only. No numerical status is proof.
"""
from fractions import Fraction as Q
from math import comb

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
from .certify import incident,states


def design_columns(cor, risk=Q(1,20), objective="minimax", bits=32,
                   tolerance=1e-7, steps=1200):
    if cor.exact(0,0) is not None or objective not in ("uniform","minimax"):
        raise ValueError("nontrivial interval and supported objective required")
    m = cor.m
    shape = (m+1,m+1)
    active = states(cor)
    ii,jj = np.array(active).T
    mask = np.zeros(shape,dtype=bool)
    mask[ii,jj]=True
    inside = (np.arange(m+1)>=cor.lo)&(np.arange(m+1)<=cor.hi)
    denom = [comb(m,k) for k in range(m+1)]
    rows,cols,xs = [],[],[]
    for i,j in active:
        ways = comb(i,j)
        for k,n in incident(m,i,j):
            x = ways*n/denom[k]
            if x>1e-18:
                rows.append(i*(m+1)+j)
                cols.append(k)
                xs.append(x)
    H = csr_matrix((xs,(rows,cols)),shape=((m+1)**2,m+1))
    frac = [np.arange(i+1)/(i+1) for i in range(m)]

    def price(gamma,penalty):
        # Hypergeometric masses multiply the per-prefix value by C(i,j).
        stop = (H@np.stack([penalty*inside,penalty*(~inside),gamma],axis=1)).reshape(*shape,3)
        val = np.zeros(shape)
        policy = np.zeros(shape,dtype=np.uint8)
        for i in reversed(range(m)):
            a = stop[i,:i+1]
            a[:,2] += ((1-frac[i])*val[i+1,:i+1]+(frac[i]+1/(i+1))*val[i+1,1:i+2])
            val[i,:i+1] = a.min(axis=1)
            policy[i,:i+1] = a.argmin(axis=1)
        return policy,val[0,0]

    def flow(policy):
        reach = np.zeros(shape)
        reach[0,0] = 1.
        for i in range(m):
            go = reach[i,:i+1]*(policy[i,:i+1]==2)
            reach[i+1,:i+1] += (1-frac[i])*go
            reach[i+1,1:i+2] += (frac[i]+1/(i+1))*go
        return reach*mask

    def table(policy):
        reach = flow(policy)
        arr = H.T@np.stack([(reach*(policy==i)).ravel() for i in range(3)],axis=1)
        return np.concatenate([np.where(inside,arr[:,0],arr[:,1]),arr[:,2]])

    rules = [np.full(shape,2,dtype=np.uint8)]
    columns = [table(rules[0])]
    best = None
    for _ in range(steps):
        a = np.stack(columns,axis=1)
        b = np.full(m+1,float(risk))
        if objective=="minimax":
            obj = np.r_[np.zeros(len(columns)),1.]
            eq = np.r_[np.ones(len(columns)),0.]
            ineq = np.column_stack([a,np.r_[np.zeros(m+1),-np.ones(m+1)]])
            b = np.r_[b,np.zeros(m+1)]
        else:
            obj = a[m+1:].mean(axis=0)
            eq = np.ones(len(columns))
            ineq = a[:m+1]
        sol = linprog(obj,A_ub=ineq,b_ub=b,A_eq=[eq],b_eq=[1.],method="highs",
                      options={"dual_feasibility_tolerance":1e-9,
                               "primal_feasibility_tolerance":1e-9})
        if not sol.success:
            sol = linprog(obj,A_ub=ineq,b_ub=b,A_eq=[eq],b_eq=[1.],method="highs-ds")
        if not sol.success:
            raise ArithmeticError(sol.message)
        shadow = np.maximum(0,-sol.ineqlin.marginals)
        penalty = shadow[:m+1]
        gamma = shadow[m+1:] if objective=="minimax" else np.full(m+1,1/(m+1))
        candidate,v = price(gamma,penalty)
        lower = v-float(risk)*sum(penalty)
        if best is None or lower>best[0]:
            best = (lower,gamma,penalty)
        if sol.fun-best[0] <= tolerance or len(rules)==steps:
            break
        column = table(candidate)
        if any(np.max(np.abs(c-column))<1e-11 for c in columns):
            break
        rules.append(candidate)
        columns.append(column)
    occ = np.zeros((*shape,3))
    for p,rule in zip(sol.x,rules):
        if p>0:
            r = p*flow(rule)
            for i in range(3):
                occ[:,:,i] += r*(rule==i)
    policy = []
    for row in occ[ii,jj]:
        if not sum(row):
            policy.append([0,0])
        else:
            policy.append([min(1<<bits,max(0,round(float((1<<bits)*z/sum(row)))))
                           for z in np.cumsum(row[:2])])
    scale = (m+1)*10**12
    _,g,q = best
    return dict(interval=list(cor),risk=str(risk),objective=objective,bits=bits,
                gamma=[round(float(scale*v)) for v in g],penalty=[round(float(scale*v)) for v in q],
                policy=policy)
