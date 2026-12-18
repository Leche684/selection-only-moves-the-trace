# Reproducing edition 1.1

[Home](../README.md) · [Audit manual](USAGE.md) · [Evidence map](EVIDENCE.md) · [Study ledger](../replay/DEVIATIONS.md)

All commands start at the project root. Use Python 3.9 or later with assertions enabled. The core verifier uses the standard library and temporary output directories. It makes no network requests. No Git account, external model, token or GPU is needed.

## Offline replay

```sh
python3 -B verify.py --quick
python3 -B verify.py
```

The quick run checks the manifest, input consistency, policy file list, unit tests, finite-state examples, original Python proofs and key reported counts. The full run also reconstructs the result tables from stored aggregates, verifies all 132 LP designs and runs the independent check of queue costs. It compares table bytes. A successful run ends with `All requested checks passed.`

For the embedded JavaScript calculations add `--web` with Node.js available. The suite checks 540 alert scenarios, 13,716 prefixes, 375 aggregate comparisons and the synthetic family's 64 possible completions. To rebuild the original interval certificates add `--cpp`. This uses a C++17 compiler with signed 128-bit integers and UBSan, defaulting to `clang++`. [Original checker](../manuscript/README.md)

```sh
python3 -B verify.py --web --cpp
python3 -B tests/check_queues.py
shasum -a 256 -c SHA256SUMS
```

`tests/check_queues.py` also runs as part of the default full check. It uses the two original loss differences directly and recreates the per-split means for all 40 families. Its outcome-aware certificate counts are a retrospective cross-check. Do not substitute this code for the prospective tool in `audit/`.

## Optional source rebuild

Only this section needs the [external inputs](../replay/SOURCES.md). The first download is approximately 320 MiB, mostly a third-party archive. The reference environment used CPython 3.12.14 with [pinned numerical packages](../requirements-replay.txt). A separate environment and data folders keep downloaded files away from the working copy. The commands below assume a POSIX shell and new folders.

```sh
python3.12 -m venv ../audit-env
. ../audit-env/bin/activate
python -m pip install -r requirements-replay.txt
python -B -m replay.prepare ../audit-input ../audit-rebuild --download
python -B -m replay.groups ../audit-input ../audit-rebuild/groups.csv
python -B -m replay.train ../audit-input ../audit-rebuild/alerts.csv --overlap ../audit-rebuild/overlap.csv --download
python -B -m replay.holdout ../audit-input ../audit-rebuild/holdout --download
python -B verify.py --inputs ../audit-input
```

The first four replay commands retrieve missing inputs only when `--download` is present. Hashes are checked on every read. The last command performs no download. It repeats the preparation, trains the small classifiers, checks eight derived files, compares the aggregate formula to 2,500 generic LPs, and then checks the offline results. Source variables and archive names are listed in [SOURCES.md](../replay/SOURCES.md). A changed remote file should trigger a hash mismatch. Preserve the pinned version instead of silently changing its hash.

The fitting routines request one numerical thread. On another platform, small differences in array libraries can move a score near a cutoff. If the byte check fails, compare the generated files in `../audit-rebuild` against `results/`, record the differing rows and keep the source archive hashes fixed. The proof and replay of the supplied aggregate counts are separate from numerical fitting.

## Policy search

The offline verifier reads the candidate decisions and prices, checks all totals with rational arithmetic and bounds the optimality gap independently of the solver. To search again in the optional environment, choose unused output paths.

```sh
python -B -m audit.design 47 27 35 -1 ../email-trial.json --objective uniform
python -B -m replay.optimize results/alerts.csv ../new-policies ../new-estimates --solve
```

The four positional counts in the first example are the number of additions, the inclusive endpoints and the orientation. The orientation is −1 when A looks better on reports alone. The design objectives `uniform` and `minimax` give equal weight to the possible totals and minimize the largest expected length, respectively. The default risk limit is 1/20 per comparison. A fresh solve can choose a different optimum or round its probabilities differently. Check its certificate and costs. Exact reproduction uses the supplied policies.

## Information-control witnesses

```sh
python3 -B -m theory.bias
python3 -B -m theory.flow examples/chain.json 4 results/chain4.json
python3 -B -m theory.flow examples/chain.json 5 results/chain5.json
python3 -B -m theory.flow examples/chain.json 100 results/chain100.json
python3 -B -m theory.flow examples/observed.json 4 results/observed4.json
python3 -B -m theory.flow examples/readout.json 2 results/readout2.json
```

The source file defines the free observation of each state, one stochastic transition matrix per action and any stage-loss caps. An optional readout constraint defines a task bit by state, gate by action and minimum expected readout. Write rationals as strings, e.g. `"1/4"`. See [observed.json](../examples/observed.json). The returned bounds enclose the relaxation of the free-cycle problem for that length. A positive lower endpoint certifies positive rate under the stated information structure. A zero value at one length cannot certify zero rate.

To generate another witness with SciPy, use a new file.

```sh
python -B -m theory.flow examples/observed.json 4 ../new-flow.json --solve
python3 -B -m theory.flow examples/observed.json 4 ../new-flow.json
```

## Manuscripts

The revised PDF is [here](../revision/Selection-Only-Moves-the-Trace.pdf). To compile its LaTeX with Tectonic, run the commands below. The first compile may fetch TeX resources if they are absent. The stored PDF is separate from the generated `main.pdf`. Time stamps and fonts can change PDF bytes.

```sh
cd revision
tectonic -X compile --untrusted --keep-logs main.tex
```

The [base paper](../manuscript/README.md) has its own source and manifest. For edition-wide checks, return to the project root.
