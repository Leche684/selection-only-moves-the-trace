# Auditing one frozen batch

[Home](../README.md) · [Paper](../revision/Selection-Only-Moves-the-Trace.pdf) · [Evidence](EVIDENCE.md) · [Rebuild](REPRODUCE.md)

Use one row per case, unchanged predictions, and a reliable reference outcome shared by the models. Choose the metrics, candidate set, margins, review method and stopping rule before looking at new labels. Keep private inputs and review records outside the project. Treat exported records as sensitive. Use opaque IDs such as `m017`, without names or contact details.

Both comparisons subtract A's error from B's error. A positive number favors A. A reversal needs opposite directions and **both** absolute differences strictly above the margin. Excluding a reversal permits a tie or an inconclusive difference. It never certifies a model for deployment.

## One candidate

For binary alerts, a flag of 1 is a prediction of positive and a flag of 0 is a prediction of negative. The two metrics are full-batch error (one unit per miss or false alert) and the proportion of alerts that are false (one minus precision). Each model must issue at least one alert.

Open the saved [offline page](../audit.html) and choose **单个候选**. It starts with an email example. It also accepts the CSV in [flags.csv](../examples/flags.csv). Headings are case-sensitive. Use UTF-8, plain commas, no quoting, and straight digits for flags. Include cases that neither model flagged. Supply a verified truth for every old alert, with a blank truth elsewhere. For follow-up in the page, export the list of new alerts, fill any known truths and reload it. A file should include all reviews so far. Importing it replaces the current progress. Exact conclusions allow any review order.

For the command line, run from the project root with Python 3.9 or later. With no IDs available, use six counts in this order.

| Argument | Meaning | Example |
|---|---|---:|
| `n` | All cases | 1721 |
| `a` | A alerts | 687 |
| `b` | B alerts | 726 |
| `t` | Genuine positives among A alerts | 639 |
| `h` | Genuine positives among cases both flag | 636 |
| `m` | B alerts missed by A, regardless of truth | 47 |

```sh
python3 -B -m audit counts 1721 687 726 639 636 47
python3 -B -m audit counts 1721 687 726 639 636 47 --reviewed 47 --hits 27
python3 -B -m audit counts 1721 687 726 639 636 47 --reviewed 47 --hits 26
```

The first result gives a reversal interval of [27,35] and feasible totals of [0,47]. The second confirms a reversal and the third excludes it. Inputs are integers. A margin of `1/200` (default for alerts) is 0.5 percentage points. Screen percentages are rounded for display. Decisions use exact arithmetic.

For different error costs and margins the Python API accepts exact fractions. The full metric below is mean cost per case. The alert metric remains the fraction of false alerts.

```python
from fractions import Fraction as Q
from audit.alerts import Alerts

case = Alerts(1721, 687, 726, 639, 636, 47)
interval = case.corridor(eps=Q(1, 200), eps_r=Q(1, 100), fp=1, fn=2)
print(interval, interval.exact(0, 0))
```

## Shared queue

The offline tab **多个候选共查** ranks cases by the number of still-open comparisons they serve. It breaks ties by input order. In the synthetic example, mark the first two requested items as negatives and observe all three verdicts. Undo the last label to reopen decisions. For real batches, use only checked outcomes. Export the review record to continue later. Reload the same original batch, then restore that JSON file. The browser page does not autosave. The file includes review outcomes and IDs.

The Python version breaks ties by a frozen random order. It may request different IDs. Choose a fresh directory for the plan.

```sh
python3 -B -m audit.family plan examples/family.csv ../family-demo --priority live
python3 -B -m audit.family check examples/family.csv ../family-demo
```

1. Use the column layout in [family.csv](../examples/family.csv). Put `id,ga,truth` first, then one named flag per candidate. For compatibility use unique ASCII column names with letters, digits or underscores, starting with a letter. Only rows flagged by A should have a truth.
2. Save the returned `plan_sha256` separately. Each check can take `--hash` followed by that digest. It checks the parsed plan and the input snapshot. A digest alone cannot prove who gathered the labels or when.
3. Review the exact `next_id`. Append one row to `../family-demo/reviews.csv` with that ID and the binary truth. Re-run `check`. Repeat until `next_id` is null or the review budget is exhausted. A missing truth leaves the comparison open.
4. Count `unique_reviews` for the family. Per-candidate charges overlap. Keep both the original plan and cumulative review log.

`--priority initial` freezes the priorities once. `--priority uniform` uses the initial random permutation throughout. Only this last order can be combined with the optional `--method anytime` or `--method target`. They allocate `--alpha` (default `1/20`) over initially unresolved comparisons. This protects all decisions in this fixed family under the specified random design, including when assessments share labels. Future candidates require a separate analysis.

## Selective answers

Here a withheld answer still has a recorded provisional prediction. Enter both answers even for cases with two zeros in the release flags. Use [paired.csv](../examples/paired.csv). Empty truths can occur anywhere. Each question needs a single correct answer. Specify `--binary` with a common two-label alphabet. The default permits both different predictions to be wrong. For instance, the choices A and B can both miss a truth of C.

```sh
python3 -B -m audit inspect examples/paired.csv --budget 2
python3 -B -m audit plan examples/paired.csv ../qa-demo --budget 2 --method anytime
python3 -B -m audit check examples/paired.csv ../qa-demo
```

The default margin here is `1/100`. A pattern name begins with E (equal answers) or D (disagreement), then A and B's release bits. The proposed allocation minimizes the larger of the two worst-case widths at the chosen budget. Several allocations can tie. A narrower range can still straddle a decision boundary. The default statistical order is proportional to stratum size. Use `--order width` to request the precision objective instead. Confidence statements require uniform sampling without replacement within each stratum.

## Following a single-comparison plan

```sh
python3 -B -m audit inspect examples/flags.csv
python3 -B -m audit plan examples/flags.csv ../flags-demo --method exact
python3 -B -m audit check examples/flags.csv ../flags-demo
```

Keep the returned plan hash separately and pass it to `check` using `--hash`. In `queue.csv` fill only the truth column, in the prepared order from the top. Keep the entire file, including trailing blanks. Run `check` after each label. Use the actual class token for selective answers. For alerts, use `1` for a genuine positive and `0` otherwise.

| Method | Applicable to | Interpretation |
|---|---|---|
| `exact` | Alerts, families, selective answers | Every completion agrees, or the verdict remains open. |
| `anytime` | Uniform alert order or uniform order within answer strata | Time-uniform finite-population confidence sets. |
| `target` | Uniform alert order | Statistical test designed for this reversal interval. Limit of 2,000 new alerts per unresolved comparison. |
| `optimized` | One binary alert comparison with a matching policy file | Randomized decision with a precommitted error cap, verified for every possible total. |

For the last option use `--method optimized --policy results/policies/47_27_35_-1_uniform.json` only on a matching table. That file uses the paper's opening interval, orientation and 5% risk limit. For a new design see [rebuilding policies](REPRODUCE.md#policy-search). The procedure saves all random draws in the plan before review. Keep the plan fixed. The cap is over random draws, with the batch fixed. Rerolling, dropping unfavorable labels, reordering by expected outcome or treating an unfinished comparison as ruled out can invalidate it.

## Group summaries

Open **只有分组汇总表** or run these commands.

```sh
python3 -B -m audit.mix examples/strata.csv 168 200
python3 -B -m audit.mix examples/strata.csv 165..170 198..205
```

Every row has a distinct stratum name followed by the two report counts. Define the same mutually exclusive, exhaustive partition for each model. The last two arguments count errors among reports, either exactly or within inclusive bounds. In the first example each model releases 908 answers. At least one common group must have a gap of 2.659 percentage points or more. A return value of zero permits composition alone to explain the observed difference in the real-rate model. Finite integer tables or known pairings can imply a stronger bound. A group gap is descriptive. It neither identifies which individuals change nor explains why.
