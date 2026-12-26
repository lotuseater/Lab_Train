# Prespecified local challenge (before running classifiers)
Design 16 independent authored bilingual story groups: 8 train, 4 dev, 4 test;
eight everyday-science and eight civil ethics. In each language, report A and B
cover the same four individual people/object scopes, with one four-state
evidence label each. A third dialogue turn is a relay, not independent
evidence. All names/identifiers are balanced in length within each case/form.
Use the 8 cyclic/reversed permutations of participant binding and two
report orders. Query a fixed participant with target-specific ethical
principle where relevant. Four labels equally frequent per group/language/order.

Primary tests: exact equality of prompt word bags and **all global/positional
features** of the already-published #173 structure audit across labels in each
group/language/order; independent template-inverse mapping and source counts;
no exact prompts repeated; group split isolation; report order invariance;
matched counterfactual group all-label accuracy. The shape features are fixed
to the #173 implementation, not chosen after seeing the new held scores.
Train-only word unigram/bigram/trigram NB and the four #173 structural
classifiers (global/position x logistic/forest) are secondary diagnostics;
no test tuning or admission. Majority 25%; a deterministic classifier that
sees only identical matched features cannot be both-correct on different-label
pairs. Report individual and paired accuracy separately, plus per-group counts.
Report lexical overlap against selected pinned earlier data, not an exhaustive
semantic dedup. Test is public; future separately authored private human-held
test remains required. This local protocol is not a timestamped external
preregistration. No model-training/retention claim.
