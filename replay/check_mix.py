"""Optional independent LP check of the histogram formula. Requires SciPy."""
import random
from scipy.optimize import linprog
from audit.mix import lower


def main():
    rng = random.Random(554392)
    worst = 0.
    for j in range(2500):
        d = rng.randint(1,15)
        p = [rng.randrange(rng.choice([2,12,100])) for _ in range(d)]
        q = [rng.randrange(rng.choice([2,12,100])) for _ in range(d)]
        if not sum(p):
            p[0] = 1
        if not sum(q):
            q[-1] = 1
        u = sorted(rng.randrange(sum(p)+1) for _ in range(2 if j%2==0 else 1))
        v = sorted(rng.randrange(sum(q)+1) for _ in range(2 if j%3==0 else 1))
        a,b = (u[0],u[-1]),(v[0],v[-1])
        result = lower(list(zip(p,q)),a,b)
        # Variables are all the stratum rates followed by their max difference.
        mat = [p+[0]*(d+1),[0]*d+q+[0]]
        mat += [[-x for x in row] for row in mat]
        rhs = [a[1],b[1],-a[0],-b[0]]
        for i in range(d):
            if p[i]*q[i]:
                for s in (1,-1):
                    row = [0]*(2*d)+[-1]
                    row[i],row[i+d] = s,-s
                    mat.append(row)
                    rhs.append(0)
        sol = linprog([0]*(2*d)+[1],A_ub=mat,b_ub=rhs,bounds=(0,1),method="highs")
        if not sol.success:
            raise ValueError(sol.message)
        gap = abs(float(result["min_gap"])-sol.fun)
        if gap>=1e-9:
            raise ArithmeticError("aggregate lower bound disagrees with independent LP")
        worst = max(gap,worst)
    print("2500 direct comparisons. Largest discrepancy",worst)


if __name__=="__main__":
    main()
