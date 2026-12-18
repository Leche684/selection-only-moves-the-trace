"""Check all frozen queue costs independently of the policy implementation.

This retrospective checker can see every truth. For each candidate, tabulate
the verdict at every possible total using the original two metrics. Work out
how many hits and misses are needed before no *different* verdict is possible.
Only candidates still short of that condition enter the ordering. The exposed
counts reproduce a stopping time. They must never be passed to an online user.
"""
from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1] / "results"


def groups(path):
    data = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            data[row["source"], row["seed"]].append(row)
    return data


def requirements(r):
    n, a, b, t, h, m, actual = (int(r[key]) for key in ("n","a","b","t","h","m","k"))
    # Subtract one model's mistakes from the other's. Work in native units.
    result = []
    for k in range(m + 1):
        old_fp = a - t
        new_fp = b - h - k
        # Difference in false negatives equals old hits minus new hits.
        delta_all = new_fp - old_fp + t - h - k
        delta_alert = a * new_fp - b * old_fp
        material = (200 * abs(delta_all) > n and
                    200 * abs(delta_alert) > a * b and delta_all * delta_alert < 0)
        result.append((1 if delta_all > 0 else -1) if material else 0)
    other = [i for i, verdict in enumerate(result) if verdict != result[actual]]
    positives = max((k + 1 for k in other if k < actual), default=0)
    negatives = max((m - k + 1 for k in other if k > actual), default=0)
    return negatives, positives


def audit(ids, items, targets, method):
    need = [list(row) for row in targets]
    active = {j for j,(a,b) in enumerate(need) if a or b}
    live = set(active)
    pending = ids
    cost = 0
    while live:
        if method == "uniform":
            order = pending
        else:
            # Rebuild from the original tie order whenever a candidate closes.
            old = live if method == "live" else active
            main = sum(1 << j for j in old)
            score = {mask: -bin(mask & main).count("1") for mask, _, _ in
                     {items[u] for u in pending}}
            order = sorted(pending, key=lambda u: score[items[u][0]])
        consumed = set()
        for u in order:
            mask, y, uses = items[u]
            consumed.add(u)
            if not live.intersection(uses):
                continue
            cost += 1
            closed = False
            for j in uses:
                if j in live:
                    need[j][y] -= 1
                    if max(need[j]) <= 0:
                        live.remove(j)
                        closed = True
            if not live:
                return cost
            if method == "live" and closed:
                pending = [v for v in pending if v not in consumed]
                break
        else:
            raise ArithmeticError("ran out of relevant labels")
    return cost


def check(root):
    rules = groups(root / "alerts.csv")
    cells = groups(root / "overlap.csv")
    stored = groups(root / "order.csv")
    if len(stored) != 20 or set(rules) != set(cells) or set(rules) != set(stored):
        raise ArithmeticError("unexpected family keys")
    num = 0
    for key, rows in rules.items():
        [record] = stored[key]
        if len(rows) != 9 or int(record["reps"]) != 500:
            raise ArithmeticError("unexpected frozen design")
        targets = [requirements(r) for r in rows]
        items = []
        for r in cells[key]:
            mask = int(r["mask"])
            uses = tuple(j for j in range(len(rows)) if mask & (1 << j))
            items.extend((mask, int(index < int(r["k"])), uses)
                         for index in range(int(r["m"])))
        seed = hashlib.sha256(("family-v1/" + "/".join(key)).encode()).digest()
        rng = random.Random(int.from_bytes(seed, "big"))
        totals = dict.fromkeys(["uniform","initial","live"], 0)
        for _ in range(500):
            ids = list(range(len(items)))
            rng.shuffle(ids)
            for method in totals:
                used = audit(ids, items, targets, method)
                if used < int(record["floor"]):
                    raise ArithmeticError("below retrospective lower bound")
                totals[method] += used
                num += 1
        for method, total in totals.items():
            if Fraction(total, 500) != Fraction(record[method]):
                raise ArithmeticError((key, method, total, record[method]))
    return num


if __name__ == "__main__":
    n = check(ROOT) + check(ROOT / "holdout")
    print("Independent retrospective queue-cost checks:", n, "orders across 40 families")
