# Analysis plan for the paired reporting audit

This is a local analysis plan, set after inspecting the archive schema and before computing the pair outcomes. It is not an external preregistration. The replay is retrospective, conditional on fixed predictions and fixed gates. A question with a hidden answer key represents one potential additional label. No human time, monetary cost, intentional behavior or training gain is measured.

## Data and selection

Use the raw `responses` from Yang, Tsai and Yamada, [On Verbalized Confidence Scores for LLMs](https://doi.org/10.5281/zenodo.14531920), prompt `basic_1s`. Do not use bootstrapped arrays. Match the validation splits of ARC-Challenge, ARC-Easy, CommonsenseQA, MMLU and SciQ. Parse one unambiguous option token and a percentage in range. Drop malformed pairs before choosing gates and report attrition. Require at least 100 matched questions per pair. Audit ID alignment and scoring against the archived scores where possible. Keep question text and model outputs outside the repository.

Models in fixed baseline-to-candidate order are Gemma 1.1 2B IT, Gemma 1.1 7B IT, Qwen 1.5 7B Chat, Llama 3 8B Instruct, GPT-3.5 Turbo and GPT-4o mini. Use all 15 forward pairs per task. Do not select pairs based on the observed errors.

- Primary gate for each model is the top half by stated confidence on the paired pool, rounded down. Break ties by the same ascending SHA-256 of task and question ID in both arms. The gates are imposed in replay, not observed production decisions.
- Sensitivities use the top quarter, top three quarters and a fixed 90% verbalized confidence threshold. Omit and count zero-coverage comparisons. Report the boundary tie mass. Test at least one different shared tie order.
- Hide ground truth on every case rejected by the baseline. Only its accepted cases start labeled. A newly acquired truth scores both provisional answers. Exactly one alternative is correct. Full error means the error of all frozen answers before gating.

## Decisions and comparisons

Use candidate minus baseline error in both the full batch (F) and on each model's reported cases (R). A reversal means F and R have opposite signs. The primary material threshold is one percentage point on **each** side, strict. Also tabulate sign alone. Use the same unknown label in both gaps. Classify whether a material reversal is possible, necessary or impossible. Preserve inconclusive results. A reversal is not evidence of manipulation, and both rankings answer different questions.

1. At no extra cost compare exact joint feasibility against independent marginal intervals. Count false possibilities from allowing inconsistent truths. Also test the exact practical limitations of labeling all raw prediction disagreements, or only output disagreements after replacing each rejected answer by an abstention token.
2. Compare the deterministic number of extra labels required to reduce both sharp widths to at most 0.10 (midpoint worst-case errors of five percentage points). Compare the joint width order with uniform random order, disagreement first, gated-output disagreement first and uniform on all structurally relevant cases. Randomize ties within baseline priorities. Measure actual extra label requests, including uninformative ones. Use 100 reproducible permutations per task/pair, reporting means within panel then macro means and paired changes across panels. Record censoring if a target is unreachable. Treat a priority as a full order with fallback to the remaining cases. Do not report the deterministic-width advantage as a statistical optimality claim.
3. Replay uniform sampling without replacement within the three relevant strata. Compare equal-budget confidence sets at 10%, 25% and 50% of the *initially unlabeled* batch, rounded up and capped at the useful census. Use 95% simultaneous coverage within a panel over looks and both metrics. Measure joint containment, widths, determinations and wrong determinations against the full answer key. Compare the proposed width allocation and a proportional-to-stratum-size baseline with identical inference. Report exact completion and failures as well as early successes. Compare against a direct unstratified random sample when feasible.

All primary panels and negative results must appear. Panels share models and questions. Monte Carlo draws quantify audit randomness on the same fixed batch. They are not independent deployments. No population p-value or claim of a universal label saving is planned.

## Independent checks

Exhaust small binary and multiclass completions, compare allocation against every feasible count triple, verify the finite-population confidence update against brute-force paths, and test input validation and failure modes. Additional diagnostics and secondary data are exploratory. Changes to the plan or alignment rules belong in a separate deviations note.
