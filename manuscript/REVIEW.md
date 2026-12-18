# Scope freeze and mathematical review

## What was repaired

The conditional score $S_X$ can vanish even when conditioning on history and gate alone gives a strictly nonzero score $S_H$. The opening example and Sections 4 and 5 illustrate this distinction. An accepted sample with a fixed predicted bit has no error variation once the true bit is specified. This is a statement about conditioning. It does not establish that no observer could detect use of the mode. The analysis uses mode-labeled population distributions. A data analyst lacking mode labels cannot compute the displayed latent moments directly.

## Independent proof paths

The proof based on conditional expectations is logically independent of the four-cell determinant. In an arbitrary law, center the error at one half and residualize the mode by its conditional mean given task and pre-message history. The difference between that product moment and the selected within-task covariance is a weighted gate covariance. Its coefficient lies in $[-1/2,1/2]$. This argument gives Lemma 3 without the fair source or information optimality.

To replace the centered product moment by $S_H$, one sufficient condition is that both the mean mode given task and history and the mean mode given gate and history coincide with the mean given history. The first equality follows from the fresh independent task. The second is forced by the zero entropy slack at a free-cost optimum. To identify the strictly positive lower bound we also require the mode-specific errors to remain constant after conditioning on the post-message record and the posterior mode probability to stay uniformly inside the unit interval. The resulting comparison is Corollary 4.

A second calculation uses the local four-cell table. Its predictions are fair, its entries are nonnegative, and the normalized selected error association is at least $4q_0q_1/(q_0+q_1)$. The absolute gate term is exactly $2p(1-p)|\delta|\,|q_1-q_0|$. The inequalities agree but have different intermediate quantities. Section 5 gives both derivations. Their common assumptions are explicit.

## Counterexamples and edge cases

| Proposed overextension | Check or counterexample |
|---|---|
| A vanishing selected task-conditioned score rules out mode use | Report only prediction one. In a freely optimal occupation the gate score equals twice the magnitude of the selected unstratified score. |
| The factor one half can be made smaller in the comparison to $|S_H|$ | The same gate gives equality at nonzero $S_H$. No sharpness claim is made for the further bound involving the minimum mode variance and readout. |
| The gate covariance may be averaged before taking absolute values | At the sharp example the two task strata have opposite gate signs. The signed gate average is zero. |
| The comparison to $|S_H|$ holds for any distribution | If $X=Z$ is fair, $U=0$ and $G=1$, both adjusted scores vanish but $S_H=1/4$. The more general centered residual identity survives. |
| A positive bound should persist at zero required readout | Never open. Both scores vanish at zero reporting. |
| A label reversal across contexts does not affect a signed test | In two equally likely public contexts exchange the mode coding. With the gate always open, signed effects cancel and the gate score is zero. |
| A biased task must leak mode information | The biased case in Section 6 attains the optimum with a constant prediction and demand-only messaging. |
| An observed zero for a single multilevel mode score implies no advantage | The symmetric three-state construction in Appendix C has offsetting pairwise contributions. |
| The interval describes the optimal policy above the free-cost cap | Only a strict cost increase is proved there. |
| The four-state perturbation certificate determines its exact sign radius | It gives a lower bound. A task-decoupling construction gives an upper bound. The exact numbers $1/70$ and $1/62$ apply to different kernels. |

## Numerical record

The independent script builds masses for $(X,Z,e,G)$ and computes covariances by pairwise differences inside strata. Its 3,125 local structured cases include 800 nontrivial equality examples with zero selected task-conditioned covariance. The 3,876 arbitrary four-observation count tables include 428 failures of the unrestricted comparison to $|S_H|$ and no failures of the general centered identity bound. These counts are deterministic stress tests. They are neither sample prevalence estimates nor separate optimal-control solutions.

The persistent-mode code checks the elimination algebra on 196,608 substitutions, a separate 3,125 four-cell grid, and 32,768 observation words for each of three parameter settings. The two 3,125-table implementations reuse the parameter grid and must not be added to claim 6,250 distinct systems. One code uses the determinant and the other uses direct weighted pairs.

The four-state study has been rebuilt from source under two precisions. Only the formal model claims in the manuscript are included. The evidence does not establish peer review, an independent codebase for the full C++ certificate, a proof-assistant check, or the ability to diagnose real model defects from accepted responses alone.

## Reference numbering

Theorem 2 gives the full interval of optimal scores and the readout threshold. Lemma 3 and Corollary 4 contain the new audit argument. The general realization, sign and prefix results appear as Theorems 5–7. The cycle theorem is Theorem 8. The finite-mode criterion and interval certificate are Propositions 9 and 10.
