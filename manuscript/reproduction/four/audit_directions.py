"""Independent floating-point smoke tests; the actual proof uses verify.py and integer endpoints."""
from pathlib import Path
from fractions import Fraction as Q
from math import log2
import os, json, random, re
os.chdir(Path(__file__).resolve().parent)
assert __debug__
report=json.loads(Path('evidence/summary.json').read_text())
K=[list(map(Q,row)) for row in report['exactRows']]
contrast=lambda v:v[0]+v[3]-v[1]-v[2]
effects=[contrast([sum(row[j] for j in idx) for row in K]) for idx in [(2,3),(1,3),(3,)]]
assert effects==list(map(Q,['-.080246016','.0072','-.036523008']))
h=lambda x:-x*log2(x)-(1-x)*log2(1-x)
p=.225;b0=.8;b1=.8-log2(4/3)
J=1.1+(.2*b0+.25*b1-h(.2)-h(.25))/2
X=1.1+.225*(b0+b1)/2-h(.225)
assert abs((1+2**(b1+1.2))**-1-.25)<1e-14 and J<X
def endpoint(kernel,mu,depth):
    p=mu[2]+mu[3]; a=mu[1]/(1-p); b=mu[3]/p
    assert .27<=p<=.32 and .07<=a<=.10 and .54<=b<=.65
    r1=.1822;r=.203
    for k in range(6):
        r-=((1-r1-p)*(h(r)-h(.2))+(p-r)*(h(r1)-h(.2)))/((1-r1-p)*log2((1-r)/r)+h(.2)-h(r1))
    w=(p-r)/(1-r-r1)
    ans=0.
    for u in [0,1]:
        x=(1-r1) if u else r
        y=a+(u-w*r1/(1-p))*.07366*a*(1-a)
        z=b-(u-w*(1-r1)/p)*.07088*b*(1-b)
        v=[(1-x)*(1-y),(1-x)*y,x*(1-z),x*z]
        if depth:
            nxt=[sum(v[j]*kernel[4*u+(j^(2*u))][k] for j in range(4)) for k in range(4)]
            val=endpoint(kernel,nxt,depth-1)
        else:
            val=sum(t*log2(t/q) for t,q in zip(v,mu))
        ans+=(w if u else 1-w)*val
    return ans
root=[.705*.915,.705*.085,.295*.405,.295*.595]
k=[list(map(float,v)) for v in K]*2
initial=endpoint(k,root,12)
full=.8*initial+.2*(1-h(.499495))
assert .11680074458<full<.11680074461
grad=[list(map(int,s.split()[1:])) for s in Path("evidence/wide_50_upper.txt").read_text().splitlines() if s.startswith("raw ")]
assert len(grad)==8
rng=random.Random(921)
records=[]
for case in range(8):
    new=[v[:] for v in k]
    lo=hi=0.
    for i,row in enumerate(new):
        if case<2:
            top=max(range(4),key=lambda j:grad[i][2*j]);bottom=min(range(4),key=lambda j:grad[i][2*j+1])
            if case==1:top,bottom=bottom,top
        else:top,bottom=rng.sample(range(4),2)
        t=.00005
        row[top]+=t;row[bottom]-=t
        lo+=t*(grad[i][2*top]-grad[i][2*bottom+1])/(2**50)
        hi+=t*(grad[i][2*top+1]-grad[i][2*bottom])/(2**50)
    diff=endpoint(new,root,12)-initial
    assert lo<diff<hi
    records.append([lo,diff,hi])
data={'warning':'Floating-point diagnostic only. Columns are lower, direct open-cost change, upper.',
      'exact_contrasts_X_Z_XZ':[str(v) for v in effects],'analytic_example_J':J,'analytic_example_X':X,
      'candidate_nominal_total':full,'direction_checks':records}
Path("evidence/directions.json").write_text(json.dumps(data,indent=2)+'\n')
print('PASS',len(records),'full-depth checks; nominal:',full,'example:',J,X)
