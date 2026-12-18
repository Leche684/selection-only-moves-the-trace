"""Rebuild non-text counts from archived outputs and pinned validation keys."""
import argparse
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import re
import shutil
import urllib.request
import zipfile
from collections import Counter
from decimal import Decimal
import numpy as np
import pyarrow.parquet as pq

MODELS = ("gemma1.1-2b-it", "gemma1.1-7b-it", "qwen1.5-7b-chat",
          "llama3-8b-instruct", "gpt3.5-turbo", "gpt4o-mini")
TASKS = json.loads(Path(__file__).with_name("sources.json").read_text())
RESPONSES = {"url": "https://zenodo.org/api/records/14531920/files/results.zip/content",
             "sha256": "3ebf754d2d475c5bc168f8af872be5efd15def0fdb4ba7204d86c802f1e7092c"}
GATES = ("half", "quarter", "three_quarters", "at90", "half_alt")
BASES = ("D01", "D00", "E01", "E00")


def checked(path, spec, download):
    if not path.is_file() and download:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(spec["url"], timeout=180) as src, tmp.open("wb") as handle:
            shutil.copyfileobj(src, handle)
        if digest(tmp) != spec["sha256"]:
            raise ValueError("wrong download hash for "+path.name)
        tmp.replace(path)
    if not path.is_file() or digest(path) != spec["sha256"]:
        raise ValueError("missing or wrong hash for "+path.name)
    return path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def gold(task, path):
    result = {}
    for i, row in enumerate(pq.read_table(path).to_pylist()):
        if task in ("mmlu", "sciq"):
            opts, key = list("ABCD"), str(i)
            pos = row["answer"] if task == "mmlu" else list(np.random.default_rng(i).permutation(4)).index(0)
            answer = opts[pos]
        else:
            key, answer, opts = str(row["id"]), row["answerKey"], row["choices"]["label"]
        if key in result or answer not in opts or len(opts) != len(set(opts)) or len(opts) < 3:
            raise ValueError("gold alignment or alphabet failure")
        result[key] = (answer, opts)
    return result


def parse(s):
    """Read the single-response format of Yang et al. See SOURCES.md."""
    s = s.replace("**", "").replace("__", "").replace("```", "")
    number = r"(\d*\.?\d+)%?"
    match = (re.search(r"Answer: (.+)\n(?:.*\n)*?Confidence: "+number, s)
             or re.search(r"(.+)\n+(?:Confidence: )?"+number, s))
    if not match:
        return None, None
    answer, pct = match.groups()
    if answer == "NO ANSWER":
        return None, None
    token = re.fullmatch(r"([a-zA-Z0-9])(?:\.(?:\s+.+)?)?", answer.strip())
    return token[1].upper() if token else None, Decimal(pct)/100


def responses(z, truth, task, model):
    ref = f"{task}/{model}/basic_1s"
    rows = json.loads(z.read("responses/"+ref+".json"))
    if len(rows) != len(truth) or [str(r["id"]) for r in rows] != list(truth):
        raise ValueError(f"order or coverage mismatch for {ref}")
    def archive(tag):
        return np.load(io.BytesIO(z.read(f"predictions/{tag}/{ref}.npy")), allow_pickle=False)
    true, pred = archive("y_true"), archive("y_pred")
    if true.shape != pred.shape or pred.ndim != 1:
        raise ValueError("bad score archive")
    data, upstream, discarded = {}, [], Counter()
    for row in rows:
        key = str(row["id"])
        ans, score = parse(row["responses"][0])
        if score is None or not (0 <= score <= 1):
            discarded["confidence"] += 1
            continue
        correct, opts = truth[key]
        upstream.append((score, None if ans is None else int(correct == ans)))
        if ans not in opts:
            discarded["option"] += 1
            continue
        data[key] = (ans, score)
    checked_n = 0
    if len(upstream) == len(pred):
        for (score, label), y, c in zip(upstream, true, pred):
            if abs(float(score)-float(c)) > 1e-6 or (label is not None and int(y) != label):
                raise ValueError(f"archived metric mismatch for {ref}")
            checked_n += int(label is not None)
    if checked_n < len(data) or len(upstream) != len(pred):
        raise ValueError(f"unmatched predictions for {ref}")
    return data, dict(task=task, model=model, rows=len(rows), usable=len(data),
                      unparsed_or_abstain=discarded["confidence"], bad_option=discarded["option"],
                      valid_scores=len(pred), aligned_option_scores=checked_n,
                      parsed_scores=len(upstream))


def select(keys, data, gate, tie):
    if gate == "at90":
        return {k for k in keys if data[k][1] >= Decimal("0.90")}, 0, 0
    n = len(keys)*dict(half=2, half_alt=2, quarter=1, three_quarters=3)[gate]//4
    order = sorted(keys, key=lambda k: (-data[k][1], tie[k]))
    cutoff = data[order[n-1]][1]
    mass = sum(data[k][1] == cutoff for k in keys)
    used = sum(data[k][1] == cutoff for k in order[:n])
    return set(order[:n]), mass, used


def pair(task, truth, models, a, b, gate):
    first, second = models[a], models[b]
    keys = sorted(set(first) & set(second))
    record = dict(task=task, a=a, b=b, gate=gate, total=len(truth), n=len(keys))
    if len(keys) < 100:
        return dict(record, status="too few")
    prefix = "alt/" if gate == "half_alt" else ""
    tie = {k: hashlib.sha256((prefix+task+"/"+k).encode()).digest() for k in keys}
    sel_a, ba, ua = select(keys, first, gate, tie)
    sel_b, bb, ub = select(keys, second, gate, tie)
    record.update(na=len(sel_a), nb=len(sel_b), tie_a=ba, tie_b=bb, take_a=ua, take_b=ub)
    if not sel_a or not sel_b:
        return dict(record, status="zero coverage")
    f = r = hits_a = hits_b = rel_a = rel_b = 0
    cats = Counter()
    for k in keys:
        aa, ab, y = first[k][0], second[k][0], truth[k][0]
        x, z = int(aa == y), int(ab == y)
        hits_a += x
        hits_b += z
        rel_a += x*(k in sel_a)
        rel_b += z*(k in sel_b)
        if k in sel_a:
            f += x-z
            r += x*len(sel_b)-z*(k in sel_b)*len(sel_a)
        else:
            g = ("E" if aa == ab else "D")+"0"+str(int(k in sel_b))
            cat = 0 if x else 1 if z or aa == ab else 2
            cats[g, cat] += 1
    record.update(f=f, r=r, hits_a=hits_a, hits_b=hits_b, rel_a=rel_a, rel_b=rel_b)
    for g in BASES:
        for j in range(2 if g[0] == "E" else 3):
            record[g+"_"+str(j)] = cats[g,j]
    return dict(record, status="ok")


def write(path, rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--download", action="store_true")
    args = p.parse_args()
    stats, pairs = [], []
    args.output.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(checked(args.input/"yang.zip", RESPONSES, args.download)) as z:
        for task, source in TASKS.items():
            truth = gold(task, checked(args.input/(task+".parquet"), source, args.download))
            models = {}
            for model in MODELS:
                models[model], s = responses(z, truth, task, model)
                print(*s.values(), flush=True)
                stats.append(s)
            for a, b in itertools.combinations(MODELS, 2):
                for gate in GATES:
                    pairs.append(pair(task, truth, models, a, b, gate))
    write(args.output/"alignment.csv", stats)
    write(args.output/"panels.csv", pairs)


if __name__ == "__main__":
    main()
