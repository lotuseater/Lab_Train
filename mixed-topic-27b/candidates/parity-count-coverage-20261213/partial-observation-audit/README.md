# Partial-observation and count-prior audit

A balanced parity label distribution does **not** imply that parity is unpredictable after an independent coordinate is hidden. That statement is exact for independent *fair* bits. In these candidate distributions the total-count prior is deliberately different. Given length n, count K and m uniformly observed coordinates, the observed number of ones S has hypergeometric probability C(K,S)C(n-K,m-S)/C(n,m). Assuming exchangeability within count classes, sum the joint probability by parity and observed count and choose the higher posterior mass. This is a hypothetical optimal reference, not measured model accuracy or a claim that the original finite row distribution is exchangeable.

| Length | PR5: missing fair-bit mass | PR5: n−1 bits | PR29: n−1 bits | PR29: count-reweight ESS/N |
|---:|---:|---:|---:|---:|
| 9 | 2.15% | 61.11% | 65.00% | 68.92% |
| 12 | 0.05% | 68.06% | 70.83% | 51.70% |
| 15 | 24.86% | 77.78% | 70.00% | 52.63% |
| 18 | 25.10% | 79.17% | 72.22% | 42.07% |
| 23 | 24.99% | 80.98% | 72.10% | 41.80% |
| 28 | 25.00% | 79.76% | 73.21% | 33.65% |
| 33 | 25.07% | 78.91% | 73.13% | 34.38% |
| 38 | 26.62% | 79.61% | 73.68% | 28.85% |

Equal-length mean n−1 accuracy: PR5 75.67%, PR29 71.27%, natural fair bits 50%. Equal-length missing binomial mass: PR5 19.23%, PR29 0%. Exact count-marginal reweighting to fair bits is therefore possible only for the complete-count candidate; it still cannot make the finite selected strings a uniform sample within count classes. ESS/N is the standard importance-weight concentration diagnostic (1/sum_k q_k²/p_k), not independent experimental cases or actual effective gradient sample size. PR5 ESS refers to the fair distribution truncated to its observed support.

**Use:** keep independent natural fair-bit and controlled count/density-shift evaluation separate; hidden-bit and truncation diagnostics must state which prior is used. For any future fair-bit-marginal training comparator, resample or reweight at the count-class level, report exact group/pair exposure and label balance, and do not infer global sequence-distribution matching. Preserve complete counterfactual and bilingual groups as appropriate. Do not use either public candidate as blind evaluation or automatically admit it to a training pack.

Executed actual V8 audit on pinned Git file contents, 11767 assertions including 126 small-n exhaustive formula comparisons, 5 malformed fixtures refused and reverse-order repeat exact. CLI uses Node SHA256 guard; CLI wrapper not separately executed. No model fitting, private eval, original candidate changes or experiment admission.
