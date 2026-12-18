"""Rebuild every certificate locally. Only requires Python 3.9+, clang++ and the standard library."""
from pathlib import Path
from fractions import Fraction as F
from subprocess import check_output
import hashlib, json, os, re, sys
os.chdir(Path(__file__).resolve().parent)
if not __debug__:
    raise RuntimeError("Do not use -O")
import prepare
out=Path("evidence")
out.mkdir(exist_ok=True)
def echo(cmd,log=None):
    v=check_output(list(map(str,cmd)),encoding="utf-8")
    if log: out.joinpath(log+".txt").write_text(v)
    return v
def dyad(text,name,b):
    a,c,n=map(int,re.search(r"^"+name+r" dyad \[(-?\d+),(-?\d+)\]/2\^(\d+)",text,re.M).groups())
    assert n==b and a<=c
    return F(a,2**n),F(c,2**n)
def parsebase(b):
    lower=[];upper=[]
    for i in range(4):
        s=echo([f"build/lower{b}",i, ".0000004" if i else ".00000006"],f"baseline_{b}_{i}")
        x=int(re.search(r"lower dyad (\d+)",s)[1])
        assert len(re.findall("cells=",s))==8
        lower.append(F(x,2**b))
    u=echo([f"build/upper{b}",12],f"baseline_{b}_upper")
    for a in re.findall(r"cost \[\d+,(\d+)\]",u):
        upper.append(F(int(a),2**b))
    assert len(upper)==2
    assert lower[0]>F(".11685401389") and lower[1]>F(".11679953407")
    assert lower[2]>F(".11680328855") and lower[3]>F(".11679859545")
    assert upper[0]<F(".11685511168") and upper[1]<F(".11680092205")
def checkmodel():
    rows=[]
    for i,b in enumerate(map(F,[".28",".32",".38",".42"])):
        a=b*b*(3-2*b)
        e=i//2;n=F(".028" if not e else ".216")
        row=[(a if z else 1-a)*(n if e^z^x else 1-n) for x in range(2) for z in range(2)]
        assert sum(row)==1 and min(row)>=F(".005356288")
        rows.append(row)
        assert a==F([".191296",".241664",".323456",".381024"][i])
        assert sum(row[2:])==F(".208583424")+F(".391693568")*e+(F(".047547392") if not e else -F(".032698624"))*(i%2)
    source=Path("robust.cpp").read_text().split("I jointCurv(I r){")[1].split("I invs")[0]
    assert list(map(F,re.findall(r"\.\d+(?=_q)",source)))==sum(rows,[])
    radius=F(".023773696")
    for e in range(2):
        L,H=rows[2*e:2*e+2]
        common=(sum(L[2:])+sum(H[2:]))/2
        for row in [L,H]:
            diff=common-sum(row[2:])
            # Preserve the conditional of Z given the new X while equalizing the two X marginals.
            r=[q*(common/sum(row[2:]) if j>=2 else (1-common)/sum(row[:2])) for j,q in enumerate(row)]
            assert min(r)>0 and sum(r)==1 and sum(r[2:])==common
            assert sum(abs(x-y) for x,y in zip(row,r))/2==abs(diff)<=radius
    assert (1-(1-2*F(".01"))**11)/2<=F(".1")<(1-(1-2*F(".01"))**12)/2
    return [[str(v) for v in row] for row in rows]
def certify(b,tag,rad,parts,shared,dc,do,shift,offset,sg,ss):
    log=f"{tag}_{b}"
    up=echo([f"build/sensitivity{b}",rad,12,parts],log+"_upper")
    lo=echo([f"build/robust{b}",rad,shared,out/(log+"_upper.txt"),dc,do,shift,offset],log+"_lower")
    assert lo.rstrip().endswith("PASS")
    assert dyad(lo,"baseUpper",b)==dyad(up,"nominalUpper",b)
    assert all(dyad(up,k,b)[1]<F(".26") for k in ['lateRisk','risk'])
    c=dyad(lo,"baseUpper",b)[1]+dyad(lo,"upperRemainder",b)[1]
    a=dyad(lo,"nominalAdjustedLower",b)[0]
    gap=dyad(lo,"gap",b)[0]
    floor=dyad(lo,"S",b)[0]
    assert a-c>=gap>F(sg) and gap>=floor*F(".0036") and floor>F(ss)
    if shared: assert c<F(".116802064") and a>F(".116802074")
    assert dyad(up,"nominalUpper",b)[1]<F(".11680074462")
    leaves=list(map(int,re.findall("cells=(\\d+)",lo)));assert len(leaves)==8
    r=dict(test=tag,precision=b,TV=rad,depth=12,partitions=parts,uniform=bool(shared),
           constants=[dc,do,shift,offset],leaves=sum(leaves),
           upperInterceptHi=str(c),lowerInterceptLo=str(a),gapLo=str(gap),covarianceLo=str(floor),
           gapDecimal=float(gap),covarianceDecimal=float(floor))
    print(tag,b,"PASS",sum(leaves),"leaves; gap >=",float(gap),"S >=",float(floor),flush=True)
    return r
def main():
    sourcefiles=sorted(list(Path('base').glob('*cpp'))+list(Path('base').glob('*.h'))+list(Path('.').glob('*.h'))+list(Path('.').glob('*.cpp'))+list(Path('.').glob('*.py')))
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sourcefiles}
    rows=checkmodel()
    cxx=os.environ.get("CXX","clang++")
    flags=["-std=c++17","-O3","-Ibase","-fno-sanitize-recover=all","-fsanitize=undefined"]
    report=dict(source_sha256=hashes,compiler=echo([cxx,"--version"]),flags=flags,exactRows=rows,tests=[])
    for b in [50,47]:
        for src in ['sensitivity','robust','base/lower','base/upper']:
            echo([cxx,*flags,f"-DPREC={b}",src+".cpp","-o","build/"+Path(src).name+str(b)])
        parsebase(b)
        for spec in [
            ("common",".00000122",3,1,".00000006",".000002001","0",".155","0.000000013","0.0000036"),
            ("margin",".000040",3,0,".000000062",".00000293","-.000005","-.063","0.00000030","0.000083"),
            ("wide",".000050",8,0,".00000006",".000003407","-.0000055","-.06","0.000000016","0.0000044")]:
            report["tests"].append(certify(b,*spec))
    (out/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print("All certificates passed.")
if __name__=="__main__": main()
