# What changed, and what can be checked

[Paper](../revision/Selection-Only-Moves-the-Trace.pdf) · [Base theory](../manuscript/The-Zero-Covariance-Trap.pdf) · [Reproduction](REPRODUCE.md) · [Limitations of the study design](../replay/DEVIATIONS.md)

## Four gaps in the original theory

| Earlier restriction | Result in this edition | Remaining boundary |
|---|---|---|
| A fair task, hidden mode labels, equal coverage and an optimal channel | Sections 2–8 define observable audits. Theorem 6 gives the coverage and composition corrections under an arbitrary law. Theorem 7 bounds within-group differences from two histograms and total error intervals. | Comparing two observed models answers a different question from recovering a latent state. Real-valued risk bounds can be conservative with integer counts. |
| Strictly positive one-step transitions and constraints averaged across histories | Appendix D permits a finite route with a common lower bound on endpoint probabilities even when some one-step transitions vanish. Theorem 11 separately imposes a conditional cap within each mode and each post-message record. | The route construction still needs slack and averages across histories. The conditional cap is proved for the full-report fair-task model. It controls a probability, not every realized outcome. |
| A sign criterion derived from a fair independent bit | Theorem 13 and [rational bounds](../results/bias.json) certify two opposite signs over the entire prior interval [1/4,3/4] for protocols within one millionth of a bit per date of the biased optimum. | Two kernels only. At prior 0.1 the base counterexample still applies. The exact biased boundary is unknown. |
| Enumerating free policy trees and checking infinitely many horizons | Appendix E constructs a flow on reachable posteriors, a finite decision under a known positive-rate gap, and a continuous-state extension with explicit grid error. | The graph can still grow exponentially. The grid needs measurable cells respecting observations and task, error control, subexponential cell counts, a mixing bound and a strictly feasible backup for the converse direction of the equivalence. Deterministic neural weight updates can fail these conditions. |

The finite examples keep the original information unit, conditional mutual information per date. The [binary chain](../examples/chain.json) has a zero relaxation at length four and a certified positive value at five. The 100-step example has 400 action flows. These are certificates for particular inputs. No claim is made that the whole continuous-state problem is easy.

## Evidence map

| Claim | Inspect | How to challenge it |
|---|---|---|
| Exactly 27 through 35 positives reverse the email ranking | [Alert counts](../results/alerts.csv), source email, split 0, MLP at 35 | Try the same 47 reviews with 26, 27, 35 and 36 hits in [the offline page](../audit.html). |
| 27 of 180 comparisons reverse at the half-point margin | [All margins](../results/alert_summary.json) and [per-comparison counts](../results/alert_audits.csv) | At zero margin there are 74 and at one point there are 14. Of the main 27, 26 come from email. |
| Separate versus joint feasibility | [Separate and joint results](../results/alert_summary.json), [shared costs](../results/families.csv) | Compare 16.01353 to 14.76346 per candidate, then 66.299 to 66.1897 per family. The accounting unit changes. |
| A zero-error audit can share labels across thresholds | [Lower-bound code](../audit/floor.py), [development](../results/order.csv) and [additional datasets](../results/holdout/order.csv) | Compare against the static order and retrospective floor as well as random order. Live loses to static in 3 of 10 phishing splits and 2 of 10 MAGIC splits. The example in Section 5 shows a case where it loses to random order in expectation. |
| 132 policies meet a 5% per-comparison cap | [Prices and decisions](../results/policies/), [profiles](../results/profiles.csv), [calibration comparator](../results/calibrated.csv), [exact checker](../audit/certify.py) | The gap below 0.000001 review is for the design objective. The policy averaging equally over all totals saves reviews but has higher achieved error than the level-search comparator. See Appendix A, Table 4. |
| Width and decision objectives diverge for archived language models | [Gates](../results/gates.csv), [label counts](../results/costs.csv), [sampling](../results/sampling.csv), [summary](../results/summary.json) | At 10% budget the width rule resolves 31.8% and the proportional rule 49.0%. Neither finds the one main reversal at 10% or 25%. Check the sensitivity to tied confidence. |
| Observed coverage matters | [Trace calculations](../results/trace.csv) and [group counts](../results/groups.csv) | Ignoring the unequal-coverage correction fails in 69 of 180 binary comparisons. In the 75 half-coverage question panels the histogram test forces a within-stratum gap in 71, versus 68 for the single total-variation check. Grouping is exploratory. |

All classifier data come from [public datasets](../replay/SOURCES.md). The neural classifiers are small models trained for these comparisons. The language-model analysis is a replay of others' frozen outputs. There was no online rollout, human annotation study, causal intervention on users or recursive LLM training. Cost counts distinct additional labels. A label that takes a minute and one that takes a day have the same cost in the tables.
