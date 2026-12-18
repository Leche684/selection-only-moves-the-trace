# Prior-art assessment for the joint audit

**Scope.** This record accompanies the preprint. The unit of comparison is a mathematical proposition. The search used public indexed records, publisher abstracts and targeted passages in accessible papers. It was a targeted prior-art search. No finding here establishes priority or rules out an equivalent theorem in different notation. No manuscript or unpublished research files were submitted to a screening service.

## Claims checked separately

1. For a bounded error, a selected centered residual moment decomposes into a within-task selected covariance and a selection covariance weighted by a centered conditional mean. This follows immediately from conditional expectation. Centering at 1/2 gives the uniform factor 1/2. We assign no priority claim to this step.
2. At the freely optimal cost, the same centered moment equals the selected covariance without task stratification. Its sign is common across histories and its magnitude has a strictly positive lower bound when readout and mode advantage are nonzero. This is where the controlled process, the fair source, the equality conditions, and the all-optima quantifier enter.
3. Under those hypotheses the coefficient 1/2 comparing the joint audit to the unstratified score cannot be reduced. Equality is witnessed by reporting only prediction one. This does not prove sharpness of the final uniform bound using the minimum posterior variance.
4. The complete interval in the gate theorem uses a separate convexification over publicly distinguished pre-message experiments. A single conditional table does not prove that statement. A threshold for one conditional statistic does not establish latent-state identifiability or invisibility to all observers.

## Searches and source checks

Queries combined the following terms, including both US and UK spellings where relevant. The search crossed selective prediction, group disparity, statistics and information-constrained control. Citation links point to the research documents. arXiv years in the manuscript use the initial posting year.

| Search family | Representative queries | Main question |
|---|---|---|
| Selective classification | selective classification group coverage disparity error conditional coverage reject option, equalized odds abstention fairness and deferral, partial coverage selective risk lower bound | Do group audits jointly bound rejection and accepted error? |
| Conditional moments | conditional covariance selective classification, covariance rejection selection disparity, conditional covariance error decomposition bounded residuals, generalized covariance measure | Does a general conditional expectation identity already account for the bound? |
| Decomposition and selection | rate decomposition Kitagawa Oaxaca Blinder composition, selection bias conditioning on a collider | Which conclusions arise simply from conditioning? |
| Information and control | uniform group sources distortion side information, action-dependent Markov demand, rationally inattentive control, transfer entropy MDP, nonanticipative rate distortion, active advantage actions | Which parts arise directly from established optimization tools? |

## Directly relevant sources

| Work and material checked | Overlap and remaining distinction |
|---|---|
| [Jones et al., Selective Classification Can Magnify Disparities Across Groups](https://arxiv.org/pdf/2010.14134), abstract and coverage analysis | Group accuracies can diverge under selection. The coverage analysis is pertinent to the motivation. We do not claim that the observation of a disparity change is new. Our comparison fixes an endogenous information optimum and averages within true-task strata. |
| [Lee et al., Fair Selective Classification Via Sufficiency](https://proceedings.mlr.press/v139/lee21b/lee21b.pdf), introduction and sufficiency passages | Controls group precision under selection, with information-theoretic conditions. Sufficiency of a learned representation and a conditional information regularizer address a different question from the lower bound forced by equality in a dynamic information converse. |
| [Schreuder and Chzhen, Classification with abstention but without disparities](https://proceedings.mlr.press/v161/schreuder21a/schreuder21a.pdf), parity definition and constraints | Studies risk minimization subject to abstention and demographic parity restrictions. This is a direct precedent for simultaneously examining decisions and rejections. Our gate score conditions on the true task and public history and takes an absolute value in each stratum. |
| [Casacuberta and Kanade, Selective Omniprediction and Fair Abstention](https://proceedings.neurips.cc/paper_files/paper/2025/file/3826a7e2a07ee41ca42eaf57ed337df4-Paper-Conference.pdf), abstract and group-coverage passages | Establishes learning guarantees for subgroup abstention and accuracy with several losses. Our population result makes no training guarantee. Its exact lower endpoint depends on fair predictions and public mixture timing. |
| [Lenders et al., Interpretable and Fair Mechanisms for Abstaining Classifiers](https://arxiv.org/pdf/2503.18826), abstract and discussion of parity and equal odds | Analyzes fair rejection and accepted performance. We treat rejection as a decision correlated with a latent mode conditional on a known task, under a controlled transition law. |
| [Shah and Peters, The Hardness of Conditional Independence Testing and the Generalised Covariance Measure](https://arxiv.org/pdf/1804.07203), residual-covariance discussion | Conditional mean residuals and covariance-based diagnostics are established. Our exact population identity alone is neither a new test nor an identification theorem. In particular we cannot estimate the gate term from accepted cases alone. |
| [Cole et al., Illustrating bias due to conditioning on a collider](https://pmc.ncbi.nlm.nih.gov/articles/PMC2846442/), mechanism and summary | Conditioning on selection can distort dependence. In the sharp example error is deterministic once task and reporting are given. No causal graph is needed to prove that degeneracy. A causal collider interpretation would require additional structural assumptions. |
| [Oaxaca and Sierminska, Oaxaca-Blinder meets Kitagawa](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0321874), abstract and comparison | Separating composition and within-group contributions has a substantial history. The centered identity here follows from the tower property, and its short proof is the most important prior-art warning. |

## Dynamic backbone

The manuscript cites [Martinian, Wornell and Zamir, Theorem 1](https://arxiv.org/pdf/cs/0412112#page=12) for the uniform-source symmetry. The comparison to [Neu, Jonsson and Gómez](https://arxiv.org/abs/1705.07798) covers regularized occupation optimization. [Shafieepoorfard, Raginsky and Meyn](https://arxiv.org/abs/1502.03762) and [Tanaka, Sandberg and Skoglund](https://arxiv.org/abs/1708.09096) motivate the distinction among stationary mutual information, transfer entropy and the precise conditioning record in this paper. [Gast, Gaujal and Khun](https://arxiv.org/pdf/2203.05207#page=10) discuss active advantages. In our model the action-cost contrast under the fixed-zero relative value is itself a familiar advantage expression. For a common penalty on the two actions, even a soft minimum other than binary entropy may have a secant slope in [0,1]. Hence the determinant algebra by itself is a weak originality claim.

The source coding, belief splitting and filtering citations in the paper cover the method rather than validating the particular proofs. These include [Wood, Linder and Yüksel](https://arxiv.org/abs/1606.09135), [Lehrer and Shaiderman](https://arxiv.org/abs/2111.14365), [He, Charalambous and Stavrou](https://arxiv.org/abs/2411.11698) and [McDonald and Yüksel](https://arxiv.org/abs/1910.08463).

## Verdict

The closest overlap for the new inequality is elementary probability, even without any paper using the same symbols. We therefore present the inequality as a corollary. In the sources checked, we did not locate a statement combining the all-optimal-protocol quantifier, the controlled persistent demand process, the complete attainable task-conditioned interval, the threshold and the sharp gate comparison. The strongest candidate contribution is the combination of the reduction and attainable interval with its precise information structure. We do not infer acceptance chances, first discovery, or behavior of deployed learning systems from this search.

