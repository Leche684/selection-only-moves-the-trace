# The Zero-Covariance Trap
## How Selective Reporting Can Hide Error Gaps

Leche684 · Preprint v1.0 · GitHub edition · [CC BY 4.0](LICENSE)

The four counts on page 1 give a way to check the audit by hand. For a computational check, run the Python suite below. To audit the four-state bounds as well, run the full suite.

## Read the paper

- [Typeset manuscript](The-Zero-Covariance-Trap.pdf) • [LaTeX entry file](paper/main.tex) • [Targeted literature comparison](PRIOR_WORK.md)
- [Scope and independent checks](REVIEW.md) • [Audit implementation](reproduction/audit.py) • [Audit results](reproduction/reference/audit.json)
- [Persistent-mode checks](reproduction/persistent.py) • [Certified endpoints](reproduction/reference/persistent.json)
- [Four-state driver](reproduction/four/verify.py) • [Four-state summary](reproduction/reference/four.json)

| Where to look | Result |
|---|---|
| pp. 1–4 | Worked example, information cost, sign theorem and common filter |
| pp. 4–6 | Theorem 2 on the full interval of audit scores and the half-readout threshold |
| pp. 6–7 | Lemma 3 and Corollary 4 on the joint audit, including the equality case |
| pp. 7–8 | Sign reversals, counterexamples and limits |
| Appendix A, p. 8 | Invariant occupations, initial law and finite witnesses |
| Appendix B, p. 11 | Cycle criterion for a strictly positive rate under separate hypotheses |
| Appendix C, p. 13 | Multiple modes, independent reset and two exact perturbation radii |
| Appendix D, p. 14 | Four-state interval certificate and perturbations |
| Appendix E, p. 19 | Finite checks, rational arithmetic and replication details |

## Compile locally

The main file uses standard LaTeX packages and an embedded bibliography. The supplied PDF was built with Tectonic 0.17.0. A first Tectonic run may fetch TeX packages. Compilation does not require a hosted document service.

```sh
cd paper
tectonic -X compile --untrusted --keep-logs main.tex
```

Alternatively run `latexmk -xelatex -interaction=nonstopmode -halt-on-error main.tex` with a local TeX installation. The alternative compiler was not tested here. Compiling in the source folder creates a new main.pdf. The supplied The-Zero-Covariance-Trap.pdf remains separate. Different PDF timestamps, font bundles or engine versions can change the PDF hash.

## Reproduce locally

From the directory containing this file, use either of the following commands.

```sh
python3 -B reproduce.py --python-only
python3 -B reproduce.py
```

The default runs the full suite, including the Python checks. It verifies the SHA-256 manifest if present, copies inputs into temporary working space and makes no network calls. This driver needs no Python packages outside the standard library.

- The Python-only suite needs Python 3.9+ and enabled assertions. Both checks compare the generated JSON objects with the two archived references. The persistent script uses binary integer comparisons for rational arithmetic and decimal outward endpoints.
- The full suite adds a C++17 compiler with 128-bit integer products, arithmetic signed right shift and undefined-behavior sanitization. The tested environment used Python 3.9.6 and Apple Clang 21.0.0 on arm64 macOS. The compiler command defaults to clang++ and can be supplied as the CXX environment variable. No GPU or model weights are used.
- A successful full check prints “All reproduction checks passed.” A change in source fingerprints, rational certificate fields or leaf counts triggers a mismatch for review. Compiler metadata can vary. The separate floating-point direction checks are diagnostic only.
- The tree under reproduction/four/evidence records generated endpoint logs. The two precision runs use the same interval implementation. To preserve reference evidence, use the top-level driver instead of directly running the inner scripts in this tree.
- On systems with shasum, `shasum -a 256 -c SHA256SUMS` checks all listed deliverables. The archive omits transient caches, built executables and local absolute working paths.

## Frozen scope

The manuscript retains the two-state demand theorem, finite-mode extension, complete reporting interval at the unconstrained optimum, joint audit corollary, realization theorem, positive-rate cycle criterion, examples and perturbation certificates. The high-readout optimizer above the free-cost capacity, general biased-source sign formulas, and identification from unlabeled modes are left open. This release includes no new neural-network experiment or empirical claim about strategic intent.

## Research disclosure

The author formulated the research questions and directed the study. ChatGPT assisted with mathematical derivations, counterexample searches, literature checks, programming and writing. Gemini provided critical feedback. The manuscript has not been peer reviewed.
