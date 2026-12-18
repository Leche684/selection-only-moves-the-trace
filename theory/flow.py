"""Finite free-block cycles via exact belief hashing and checked LP bounds.

Use JSON fractions or integers. Solver calls are optional. Verification uses
only the standard library, exact fractions and rational entropy enclosures.
"""
from fractions import Fraction as F
from functools import lru_cache
import argparse
import json
from pathlib import Path


def frac(x):
    if type(x) not in (int,str):
        raise ValueError("encode rational inputs as integers or quoted fractions")
    return F(x)


def unit(x):
    x = frac(x)
    if not 0<=x<=1:
        raise ValueError("expected a rational in [0,1]")
    return x


def dot(p,v):
    return sum((a*b for a,b in zip(p,v)),F(0))


def ln_unit(x):
    """1 <= x <= 2. Remainder bounded by a geometric tail."""
    if not 1<=x<=2:
        raise ValueError("range reduction failed")
    r = (x-1)/(x+1)
    v,total = r,F(0)
    for j in range(22):
        total += 2*v/(2*j+1)
        v *= r*r
    return total,total+2*v/(45*(1-r*r))


@lru_cache(maxsize=4096)
def entropy(x):
    if x in (0,1):
        return F(0),F(0)
    if x == F(1,2):
        return F(1),F(1)
    lo,hi = ln_unit(F(2))
    left,right = F(0),F(0)
    for y in (x,1-x):
        s = y.denominator.bit_length()-y.numerator.bit_length()
        if y*(1<<s)<1:
            s += 1
        a,b = ln_unit(y*(1<<s))
        left += y*(s-b/lo)
        right += y*(s-a/hi)
    grid = 1<<55
    return max(F(0),F((left*grid).__floor__(),grid)),min(F(1),F((right*grid).__ceil__(),grid))


def normalize(v,unit=1<<26):
    v = [max(0,round(unit*float(x))) for x in v]
    if not sum(v):
        v[0] = 1
    return v


def simplex(x,n):
    if len(x)!=n or any(type(t) is not int or t<0 for t in x) or not sum(x):
        raise ValueError("invalid mass vector")
    return [F(j,sum(x)) for j in x]


class Graph:
    def __init__(self,spec,horizon):
        if not isinstance(horizon,int) or horizon<1:
            raise ValueError("positive integer horizon required")
        self.n = horizon
        self.obs = spec["observation"]
        m = self.m = len(self.obs)
        if m<2:
            raise ValueError("need at least two states")
        self.T = [[[unit(x) for x in r] for r in a] for a in spec["kernel"]]
        A = self.A = len(self.T)
        if not A or any(len(a)!=m or any(len(r)!=m or sum(r)!=1 for r in a) for a in self.T):
            raise ValueError("expected A by m by m stochastic kernel")
        self.ell = [[[unit(x) for x in row] for row in u["values"]] for u in spec["losses"]]
        self.b = [unit(u["cap"]) for u in spec["losses"]]
        if any(len(h)!=A or any(len(row)!=m for row in h) for h in self.ell):
            raise ValueError("expected A by m loss arrays")
        self.read = spec.get("readout")
        if self.read:
            self.x = tuple(map(unit,self.read["bit"]))
            self.g = tuple(map(unit,self.read["gate"]))
            self.u = unit(self.read["floor"])
            if len(self.x)!=m or len(self.g)!=A or not set(self.x+self.g)<={0,1}:
                raise ValueError("invalid task or gate")
        self.J = len(self.b)+int(bool(self.read))
        self.layers = [[tuple(F(i==s) for i in range(m)) for s in range(m)]]
        self.step,self.edges,self.last = {},{},{}
        for t in range(horizon):
            targets = {}
            for j,p in enumerate(self.layers[t]):
                for a in range(A):
                    k = t,j,a
                    val = [dot(p,ell[a])-cap for ell,cap in zip(self.ell,self.b)]
                    lo,hi = val[:],val[:]
                    if self.read:
                        l,h = entropy(dot(p,self.x))
                        lo.append(self.u-self.g[a]*(1-l))
                        hi.append(self.u-self.g[a]*(1-h))
                    self.step[k] = (lo,hi)
                    q = tuple(dot(p,col) for col in zip(*self.T[a]))
                    if t+1==horizon:
                        self.last[k] = q
                    else:
                        links = []
                        for o in dict.fromkeys(self.obs):
                            mass = sum(x for x,y in zip(q,self.obs) if o==y)
                            if not mass:
                                continue
                            new = tuple(x/mass if o==y else F(0) for x,y in zip(q,self.obs))
                            links.append((targets.setdefault(new,len(targets)),mass))
                        self.edges[k] = links
            if t+1<horizon:
                self.layers.append(list(targets))
        self.nodes = [(t,j) for t,layer in enumerate(self.layers) for j in range(len(layer))]

    def primal(self,cert):
        start = simplex(cert["start"],self.m)
        if len(cert["policies"])!=len(self.nodes):
            raise ValueError("missing prescriptions")
        pol = {k:simplex(row,self.A) for k,row in zip(self.nodes,cert["policies"])}
        cost = F(0)
        current = start
        for t,layer in enumerate(self.layers):
            after = [F(0)]*(self.m if t+1==self.n else len(self.layers[t+1]))
            violation = [F(0)]*self.J
            for j in range(len(layer)):
                for a,v in enumerate(pol[t,j]):
                    z = current[j]*v
                    if not z:
                        continue
                    k = t,j,a
                    for i,l in enumerate(self.step[k][1]):
                        violation[i] += z*l
                    for i,f in (enumerate(self.last[k]) if k in self.last else self.edges[k]):
                        after[i] += z*f
            if sum(after)!=1:
                raise ArithmeticError("lost mass")
            cost = max([cost]+violation)
            current = after
        return max(cost,sum(abs(x-y) for x,y in zip(start,current))/2)

    def dual(self,cert):
        h,g = cert["rows"],cert["terminal"]
        if (len(h)!=self.J*self.n or len(g)!=self.m or
                any(type(x) is not int or x<0 for x in h+g)):
            raise ValueError("bad dual inputs")
        denom = sum(h)+max(g)
        if not denom:
            return F(0)
        # Bellman recursion with Lagrange prices. The potential g is charged
        # positively on the final physical state and negatively on the first.
        v = {}
        for t,j in reversed(self.nodes):
            choices = []
            for a in range(self.A):
                k = t,j,a
                inc = dot(self.step[k][0],h[t*self.J:(t+1)*self.J])
                later = (dot(g,self.last[k]) if k in self.last else
                         sum(p*v[t+1,y] for y,p in self.edges[k]))
                choices.append(inc+later)
            v[t,j] = min(choices)
        return max(F(0),min(v[0,i]-g[i] for i in range(self.m))/denom)

    def verify(self,cert):
        lower,upper = self.dual(cert),self.primal(cert)
        if lower>upper or upper>1:
            raise ArithmeticError("invalid certificate")
        return {"horizon":self.n,"nodes":len(self.nodes),"flows":len(self.step),
                "lower":str(lower),"upper":str(upper),"zero_certified":upper==0,
                "positive_certified":lower>0}

    def solve(self):
        from scipy.optimize import linprog
        from scipy.sparse import coo_matrix
        from numpy import zeros
        idx = {k:i for i,k in enumerate(self.step)}
        ids = {k:i for i,k in enumerate(self.nodes)}
        # variables are flows, positive terminal variation and z
        off = len(idx)
        dim = off+self.m+1
        L = self.J*self.n
        u,e = [],[]
        for (t,j,a),i in idx.items():
            k = t,j,a
            e.append((ids[t,j] if t else 0,i,1))
            if k in self.last:
                for f,x in enumerate(self.last[k]):
                    u.append((L+f,i,float(x)))
            else:
                for f,x in self.edges[k]:
                    e.append((ids[t+1,f],i,-float(x)))
            if t==0:
                u.append((L+j,i,-1))
            for h,x in enumerate(self.step[k][0]):
                u.append((t*self.J+h,i,float(x)))
        for i in range(L):
            u.append((i,dim-1,-1))
        for i in range(self.m):
            u.extend([(L+i,off+i,-1),(L+self.m,off+i,1)])
        u.append((L+self.m,dim-1,-1))
        def build(vals,n):
            x,y,c = zip(*vals)
            return coo_matrix((c,(x,y)),shape=(n,dim)).tocsr()
        obj,rhs = zeros(dim),zeros(len(ids))
        obj[-1]=rhs[0]=1
        res = linprog(obj,A_ub=build(u,L+self.m+1),b_ub=zeros(L+self.m+1),
                      A_eq=build(e,len(ids)),b_eq=rhs,method="highs")
        if not res.success:
            raise ArithmeticError(res.message)
        marg = [max(0,round(-v*10**12)) for v in res.ineqlin.marginals]
        flows = [[max(0,res.x[idx[t,j,a]]) for a in range(self.A)] for t,j in self.nodes]
        return dict(rows=marg[:L],terminal=marg[L:-1],
                    start=normalize([sum(r) for r in flows[:self.m]]),
                    policies=[normalize([v/sum(r) for v in r] if sum(r)>0 else r) for r in flows])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("n",type=int)
    p.add_argument("witness",type=Path)
    p.add_argument("--solve",action="store_true")
    a = p.parse_args()
    graph = Graph(json.loads(a.file.read_text()),a.n)
    if a.solve:
        cert = graph.solve()
        with a.witness.open("x") as f:
            json.dump(cert,f,separators=(",",":"))
            f.write("\n")
    else:
        cert = json.loads(a.witness.read_text())
    print(json.dumps(graph.verify(cert),indent=2))


if __name__=="__main__":
    main()
