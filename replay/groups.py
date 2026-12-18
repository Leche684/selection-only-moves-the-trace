"""Extra tabulation after the initial language-model replay. Counts only."""
import argparse
import hashlib
from itertools import combinations
from pathlib import Path
import zipfile
from .prepare import TASKS,MODELS,GATES,RESPONSES,checked,gold,responses,select,write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    out = []
    with zipfile.ZipFile(checked(args.input/"yang.zip",RESPONSES,False)) as z:
        for task,source in TASKS.items():
            truth = gold(task,checked(args.input/(task+".parquet"),source,False))
            models = {m:responses(z,truth,task,m)[0] for m in MODELS}
            for a,b in combinations(MODELS,2):
                A,B = models[a],models[b]
                ids = sorted(set(A)&set(B))
                for gate in GATES:
                    lead = "alt/" if gate=="half_alt" else ""
                    tie = {x:hashlib.sha256((lead+task+"/"+x).encode()).digest() for x in ids}
                    ra = select(ids,A,gate,tie)[0]
                    rb = select(ids,B,gate,tie)[0]
                    for agree in (0,1):
                        keys = {x for x in ids if (A[x][0]==B[x][0])==agree}
                        i,j = keys&ra,keys&rb
                        out.append(dict(task=task,a=a,b=b,gate=gate,agree=agree,n=len(keys),
                            na=len(i),nb=len(j),ea=sum(A[x][0]!=truth[x][0] for x in i),
                            eb=sum(B[x][0]!=truth[x][0] for x in j)))
    write(args.output,out)


if __name__=="__main__":
    main()
