# Input provenance

This edition distributes aggregate counts and fitted decision tables. The examples with individual IDs are synthetic. Download upstream material only if you need to re-create those counts. The authors of the data retain their rights and terms. The project license applies to our original work. [Reconstruction instructions](../docs/REPRODUCE.md)

## Classifier comparisons

All four datasets are credited to the UCI Machine Learning Repository. The downloaded ZIP digests are enforced in [train.py](train.py) and [holdout.py](holdout.py). No message bodies, website addresses, row-level feature vectors, personal IDs or trained weights are included in the repository.

| Source and attribution | Local input | Rows | Distinct groups | Conflicting groups removed | Retained |
|---|---|---:|---:|---:|---:|
| [Spambase](https://doi.org/10.24432/C53G6X), M. Hopkins, E. Reeber, G. Forman and J. Suermondt | `94.zip` | 4,601 | 4,207 | 3 | 4,204 |
| [SMS Spam Collection](https://doi.org/10.24432/C5CC84), T. Almeida and J. Hidalgo | `228.zip` | 5,574 | 5,159 | 0 | 5,159 |
| [Phishing Websites](https://doi.org/10.24432/C51W2X), R. Mohammad and L. McCluskey | `327.zip` | 11,055 | 5,785 | 64 | 5,721 |
| [MAGIC Gamma Telescope](https://doi.org/10.24432/C52C8B), R. Bock | `159.zip` | 19,020 | 18,905 | 0 | 18,905 |

Deduplication precedes splitting. For SMS, normalize case and whitespace. For other tasks, use numerical feature vectors. With the split index prepended, the first 64 bits of SHA-256 assign about 60% to development. All relative savings refer to these retained datasets. Positive means spam for the first two, class −1 for Phishing Websites and simulated gamma signal `g` for MAGIC. This last dataset is a simulation.

The SMS features use training-set word and bigram counts, up to 2,048 terms and row-normalized TF-IDF. Email features use `log1p`. Other numerical features use raw coordinates. Training-only scales center and standardize numerical features, then clip to ±5. Each of ten splits per dataset fits logistic regression (180 full-batch Adam steps, learning rate 0.08) and a 32-unit ReLU network (90 steps, 0.015). Thresholds are 0.20, 0.35, 0.50, 0.65 and 0.80. One logistic threshold, 0.50, is the common baseline.

The bit positions in `overlap.csv` follow the nine consecutive rows for that family in `alerts.csv`. The least significant bit represents the first rule. `m` counts new alerts with that membership pattern. `k` counts positives hidden during ordering. No record belongs to two different patterns.

## Replay of language-model predictions

D. Yang, Y.-H. H. Tsai and M. Yamada, [On Verbalized Confidence Scores for LLMs](https://arxiv.org/abs/2412.14737), [prediction archive](https://doi.org/10.5281/zenodo.14531920). [prepare.py](prepare.py) checks the digest of the authors' `results.zip` stored locally as `yang.zip`. The parser is specific to the percentage-confidence, single-response `basic_1s` format. Only archived outputs were used. No live model query or model fine-tuning is required.

The separate validation keys come from [AI2 ARC](https://huggingface.co/datasets/allenai/ai2_arc) (Challenge and Easy), [CommonsenseQA](https://huggingface.co/datasets/tau/commonsense_qa), [MMLU](https://huggingface.co/datasets/cais/mmlu) and [SciQ](https://huggingface.co/datasets/allenai/sciq). [sources.json](sources.json) records the exact revisions, paths and SHA-256 hashes. Store the files under their keys plus `.parquet`. Follow each provider's terms.

- Use the archive IDs for ARC and CommonsenseQA. MMLU and SciQ use the validation row number. For SciQ recover the location of the originally first correct choice using the archived convention, NumPy's default generator seeded by that row number and a permutation of four choices.
- Check counts and ordered IDs against the validation data. Compare each parsed confidence to the supplied confidence array to within 0.000001. Check every available option score against the archive. Derive the final scoring key from the validation split. An invalid option with a valid confidence is excluded from the usable set.
- Of 27,726 model responses, 124 lack a usable confidence and 62 more have an invalid option. There are 27,602 score matches, 27,565 option-score checks and 27,540 usable outputs. A panel uses only the intersection of its two valid ID sets. This removes 907 of 69,315 pair–question rows. [Alignment counts](../results/alignment.csv)
- Each pair uses imposed confidence gates for both models. Reported confidence can have large ties. The main order uses a common hash of the task and question ID. The alternate tie order is recorded separately. The original observed outputs do not establish real deployment abstentions.

## Analysis sequence

The [paired-output plan](DESIGN.md) came first. We then wrote the [binary-alert plan](ALERT_PLAN.md), followed by [policy search](OPTIMIZATION.md), [joint queues](FAMILIES.md), [order comparisons](ORDER.md) and [two additional datasets](HOLDOUT.md). Each follow-up was motivated by earlier results. These local records have no trusted external timestamp. See [implementation notes and deviations](DEVIATIONS.md).
