# Selection Only Moves the Trace

**A replacement filter made 95 mistakes. The incumbent made 104. Why did the replacement look worse in the review queue?**

[Read the 19-page paper](revision/Selection-Only-Moves-the-Trace.pdf) · [Try the offline audit](audit.html) · [Run the checks](docs/REPRODUCE.md) · [中文说明](README.zh-CN.md)

In a held-out batch of 1,721 emails, the incumbent produced 48 false alerts out of 687. Its replacement produced 63 out of 726. A reviewer looking only at alerts would prefer the incumbent. On the full batch the replacement made fewer errors.

The ranking depends on just **47 new alerts**. With a margin of half a percentage point on both measures, the rankings conflict exactly when **27 to 35** of those 47 are genuine positives. The withheld labels give 27. Changing that count by one can change the decision.

## Start with the records you have

| Available records | What the audit can answer | First step |
|---|---|---|
| Two binary alert rules, all old alerts reviewed | Which missing labels can reverse the ranking? | [Single candidate](docs/USAGE.md#one-candidate) |
| Several candidate rules on the same cases | Which label can settle several comparisons at once? | [Shared queue](docs/USAGE.md#shared-queue) |
| Report counts by group and two overall error counts | How large must at least one within-group difference be? | [Group summaries](docs/USAGE.md#group-summaries) |
| Provisional answers plus separate release flags | How many labels would narrow both error gaps? | [Selective answers](docs/USAGE.md#selective-answers) |

For the Chinese offline interface, download [audit.html](audit.html) and open the saved file in a modern browser. The file contains the interface and calculations. It makes no network requests. The English command line uses Python 3.9+ with the standard library.

```sh
python3 -B -m audit counts 1721 687 726 639 636 47
python3 -B -m audit.mix examples/strata.csv 168 200
python3 -B verify.py --quick
```

The alert test needs one shared, reliable truth per case. It counts errors among alerts using **the alerts as denominator**. It cannot recover either model's absolute error rate from these counts. If intervention changes the outcome, obtain a causal design before using these comparisons.

## How much work did sharing save?

In [180 spam comparisons](results/alert_summary.json), 27 rankings reversed beyond both margins. A joint test reduced the mean expected number of reviews by 7.81% over separate exact checks when each comparison paid for its own labels. With nine candidates sharing the same labels, the reduction fell to **0.16%**. The order in which we checked cases mattered more.

| Dataset | Uniform | Static priority | Updated priority | Saved vs uniform | Saved vs static |
|---|---:|---:|---:|---:|---:|
| [Phishing Websites](https://doi.org/10.24432/C51W2X) | 170.07 | 151.66 | 150.66 | 11.41% | 0.66% |
| [MAGIC Gamma Telescope](https://doi.org/10.24432/C52C8B), simulated | 1,084.04 | 1,029.86 | 997.99 | 7.94% | 3.09% |

Each entry averages distinct new labels over ten overlapping splits and 500 shared random orders per split. Static priority counts how many initially unresolved comparisons need a case. Updated priority recomputes that count as comparisons close. Both use exact stopping. A counterexample in Section 5 shows when updating loses. These are retrospective replays under a [locally fixed protocol](replay/HOLDOUT.md). Savings compare numbers of labels, without pricing human time. [Split-level results](results/holdout/order.csv) · [Evidence and limits](docs/EVIDENCE.md)

**The language-model result is more modest.** Six models and five validation sets yielded one reversal above both one-point margins in the 75 half-coverage comparisons. The joint check removed no extra direction in any of 375 settings. A rule that narrows worst-case ranges saved labels for precision, yet performed worse than proportional sampling for early decisions. [Source records and reconstruction](replay/SOURCES.md)

## The original 400-case puzzle

Suppose there are 100 tasks in each truth-by-mode cell. Only predictions of one enter the report.

| Truth | Mode 0 reported | Mode 1 reported | Within each row |
|---|---:|---:|---|
| Zero | 20 | 30 | Every report is wrong |
| One | 80 | 70 | Every report is correct |
| Total | 100 | 100 | Equal coverage |
| Error among reports | 20% | 30% | Ten points apart |

Within each row, error is constant. Its covariance with mode is zero. The two modes change which tasks reach the report. The pooled score is 1/80 and the mean absolute selection covariance is 1/40. [Exact arithmetic](manuscript/reproduction/reference/audit.json)

The [original control paper](manuscript/The-Zero-Covariance-Trap.pdf) gives the optimal reporting interval in its fair-bit model. [The new paper](revision/Selection-Only-Moves-the-Trace.pdf) starts with observable comparisons, derives corrections for unequal coverage and case mix, then revisits conditional constraints, biased priors and computing a positive-rate witness. Distinct reviews and conditional information in bits are separate quantities.

## Project record

Leche684 (2026). *Selection Only Moves the Trace: Auditing Model Ranking Reversals with Missing Labels*. Working paper, edition 1.1. Please include the commit identifier when citing a checkout.

The author formulated the questions and directed the study. ChatGPT assisted with the proofs, implementation, analysis and writing. Gemini provided critical feedback. The papers have not been peer reviewed. The material establishes no intentional concealment or improvement in recursive training.

[CC BY 4.0](LICENSE) · [Citation](CITATION.cff) · [LaTeX](revision/main.tex) · [Original proofs](manuscript/README.md) · [Data credits](replay/SOURCES.md)
