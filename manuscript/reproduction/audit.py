"""Independent finite checks. Python 3.9+, exact rational masses, no data files."""
from fractions import Fraction as F
from itertools import product
from collections import defaultdict, Counter
import json
if not __debug__:
    raise RuntimeError("Assertions required")

# A row is (X,Z,error,G). Compute weighted conditional covariances
# from pair differences, avoiding the determinant used in the paper.
def measured(law):
    assert sum(law.values()) == 1 and min(law.values()) >= 0
    def split(j, keys, admitted=False, absolute=False):
        out = F(0)
        tables = defaultdict(list)
        for row, w in law.items():
            if w and (not admitted or row[3]):
                tables[tuple(row[k] for k in keys)].append((row, w))
        for table in tables.values():
            s = sum(w for _,w in table)
            t = sum((x[j]-y[j])*(x[1]-y[1])*u*v
                    for x,u in table for y,v in table)/(2*s)
            out += abs(t) if absolute else t
        return out
    sx = split(2,[0],True)
    sh = split(2,[],True)
    gate = split(3,[0],absolute=True)
    signed = split(3,[0])
    residual = F(0)
    for x in (0,1):
        mass = sum(w for t,w in law.items() if t[0]==x)
        if not mass:
            continue
        p = sum(t[1]*w for t,w in law.items() if t[0]==x)/mass
        residual += sum(w*(z-p)*(e-F(1,2))*g for (j,z,e,g),w in law.items() if j==x)
    assert abs(residual-sx)<=gate/2
    return sx,sh,gate,signed,residual

def induced(p,d0,d1,a,b):
    out = defaultdict(F)
    for z,x,e,g in product(range(2),repeat=4):
        u=x^e
        prob=(2*a,2*b)[u]
        d=(d0,d1)[z]
        out[x,z,e,g]+=(p if z else 1-p)*(d if e else 1-d)*(prob if g else 1-prob)/2
    return out

def weak_compositions(n,k):
    if k==1:
        yield (n,)
    else:
        for x in range(n+1):
            for tail in weak_compositions(n-x,k-1):
                yield (x,)+tail

def main():
    counts=Counter()
    for p,d0,d1 in product([F(i,6) for i in range(1,6)],repeat=3):
        for q0,q1 in product([F(i,8) for i in range(5)],repeat=2):
            sx,sh,g,sg,r=measured(induced(p,d0,d1,q0,q1))
            assert r==sh==(d1-d0)*p*(1-p)*(q0+q1)
            assert g==2*abs(d1-d0)*p*(1-p)*abs(q1-q0)
            assert sg==0 and abs(sx)+g/2>=abs(sh)
            counts["structured"]+=1
            if sx==0 and sh:
                assert g==2*abs(sh)
                counts["sharp_nontrivial"]+=1
    # Enumerate every empirical distribution of four observations on 16 atoms.
    # Test the centered residual inequality, then attack replacing it by sh.
    atoms=list(product(range(2),repeat=4))
    for c in weak_compositions(4,16):
        sx,sh,g,sg,r=measured({x:F(n,4) for x,n in zip(atoms,c) if n})
        counts["arbitrary"]+=1
        counts["unadjusted_extension_fails"]+=int(abs(sh)>abs(sx)+g/2)
    assert counts["arbitrary"]==3876 and counts["unadjusted_extension_fails"]>0
    assert counts["structured"]==3125 and counts["sharp_nontrivial"]==800
    # X=Z, U=0, G=1. No mode use conditional on X.
    confounded=measured({(0,0,0,1):F(1,2),(1,1,1,1):F(1,2)})
    assert confounded==(0,F(1,4),0,0,0)
    a=measured(induced(F(1,2),F(1,5),F(3,10),0,F(1,2)))
    assert a==(0,F(1,80),F(1,40),0,F(1,80))
    # Opposite public contexts cancel the signed error association.
    hi=measured(induced(F(1,2),F(1,5),F(3,10),F(1,2),F(1,2)))
    lo=measured(induced(F(1,2),F(3,10),F(1,5),F(1,2),F(1,2)))
    assert hi[0]==-lo[0]!=0 and hi[2]==lo[2]==0
    print(json.dumps(dict(counts=dict(counts),order=["SX","SH","AG","signed_gate","residual"],
                          confounded=list(map(str,confounded)),sharp=list(map(str,a))),
                     indent=2,sort_keys=True))

if __name__=="__main__":
    main()

