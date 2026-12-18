"""Check a finite-population stopping policy and a dual witness using integers."""
from fractions import Fraction as Q
from math import comb, lcm
from .alerts import Corridor


def states(cor):
    return [(i,j) for i in range(cor.m) for j in range(i+1) if cor.exact(i,j) is None]


def incident(m,i,j):
    for k in range(j,j+m-i+1):
        yield k,comb(m-i,k-j)


def decode(certificate):
    cor = Corridor(*certificate["interval"])
    if not (0<=cor.lo<=cor.hi<=cor.m and abs(cor.direction)==1 and cor.exact(0,0) is None):
        raise ValueError("expected a nontrivial count interval")
    return cor


def costs(cor, policy, bits):
    """Exact E_K tau and P_K(error) before mixing with a full census.

    At each ambiguous prefix with i observations and j successes, draw a
    uniform integer in [0,2**bits). The first cutoff excludes, the second
    includes, the rest continue. All conclusive prefixes stop immediately.
    """
    m = cor.m
    if not 1<=bits<=64:
        raise ValueError("unsupported precision")
    unit = 1<<bits
    ambiguous = states(cor)
    if len(policy)!=len(ambiguous):
        raise ValueError("wrong policy length")
    paths = {(0,0):1}
    fees,errors = [0]*(m+1),[0]*(m+1)
    for (i,j),(zero,one) in zip(ambiguous,policy):
        if type(zero) is not int or type(one) is not int or not 0<=zero<=one<=unit:
            raise ValueError("invalid probabilities")
        entry = paths.pop((i,j),0)
        if not entry:
            continue
        go = entry*(unit-one)
        for child in ((i+1,j),(i+1,j+1)):
            if cor.exact(*child) is None:
                paths[child] = paths.get(child,0)+go
        shift = bits*(m-i-1)
        for k,mult in incident(m,i,j):
            fees[k] += (go*mult)<<shift
            bad = zero if cor.lo<=k<=cor.hi else one-zero
            errors[k] += (entry*bad*mult)<<shift
    if paths:
        raise ArithmeticError("unprocessed states")
    den = [comb(m,k)<<(bits*m) for k in range(m+1)]
    return ([Q(x,d) for x,d in zip(fees,den)],[Q(x,d) for x,d in zip(errors,den)])


def dual(cor,risk,mode,gamma,penalty):
    """Any prices, independent of solver optimality, lower-bound the optimum."""
    m = cor.m
    if (len(gamma)!=m+1 or len(penalty)!=m+1 or sum(gamma)<=0 or
        any(type(v) is not int or v<0 for v in gamma+penalty)):
        raise ValueError("bad prices")
    if mode not in ("uniform","minimax") or (mode=="uniform" and len(set(gamma))>1):
        raise ValueError("wrong objective")
    base = lcm(*(comb(m,k) for k in range(m+1)))
    scale = [base//comb(m,k) for k in range(m+1)]
    price = [v*d for v,d in zip(penalty,scale)]
    weight = [v*d for v,d in zip(gamma,scale)]
    values = {}
    for i,j in reversed(states(cor)):
        stop = [0,0]
        more = values.get((i+1,j),0)+values.get((i+1,j+1),0)
        for k,mult in incident(m,i,j):
            stop[0 if cor.lo<=k<=cor.hi else 1] += mult*price[k]
            more += mult*weight[k]
        values[i,j] = min(*stop,more)
    return max(Q(0),(Q(values[0,0],base)-risk*sum(penalty))/sum(gamma))


def certify(cert):
    cor = decode(cert)
    risk = Q(cert["risk"])
    if not 0<=risk<1:
        raise ValueError("invalid risk")
    mode = cert["objective"]
    lower = dual(cor,risk,mode,cert["gamma"],cert["penalty"])
    fee,err = costs(cor,cert["policy"],cert["bits"])
    # Conservative repair of any risk overrun due to floating LP or rounding.
    keep = min(Q(1),risk/max(err)) if max(err) else Q(1)
    costs_final = [v*keep+(1-keep)*cor.m for v in fee]
    upper = max(costs_final) if mode=="minimax" else sum(costs_final)/(cor.m+1)
    final = [v*keep for v in err]
    if lower>upper or max(final)>risk:
        raise ArithmeticError("inconsistent proof")
    return dict(lower=lower,upper=upper,gap=upper-lower,max_risk=max(final),
                keep=keep,expected=costs_final,risk=final)


def choose(cert, labels, randbelow):
    """Execute once on a fresh random permutation. Return a requested length
    if the caller supplies the entire shuffled label stream. Never restart.
    randbelow must give fresh independent uniform integers.
    """
    cor = decode(cert)
    checks = certify(cert)
    keep = checks["keep"]
    use_plan = randbelow(keep.denominator)<keep.numerator
    table = dict(zip(states(cor),cert["policy"]))
    j = 0
    it = iter(labels)
    for i in range(cor.m+1):
        hard = cor.exact(i,j)
        if i==cor.m or use_plan:
            if hard is not None:
                return i,hard
            a,b = table[i,j]
            draw = randbelow(1<<cert["bits"])
            if draw<b:
                return i,0 if draw<a else cor.direction
        y = next(it)
        if y not in (0,1):
            raise ValueError("nonbinary label")
        j += y
    raise AssertionError("unreachable")
