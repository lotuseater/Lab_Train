# Question subject retry, board 13743

Six disjoint groups of twelve synthetic bilingual worlds, 336 prompts per split.
Derived from reasoning-span-13721. Fit learns contextual roles and logistic
weights. Cal selects the cutoff. Sealed and confirm were inspected before
the ambiguity veto was added. Audit is the subsequent Native holdout.
Checksign was held out after adding the rule sign veto. Confirm, checksign and audit mix invented and ordinary words. The same templates recur
throughout. No independent author or long-proof transfer is implied.

Half the unknown cases have a missing prerequisite even though both facts
mention the queried subject. The other half assign the prerequisite to
another person. Each pair swaps the requested label on a fixed world.
These are research splits only. Keep all views together. Never put calibration
or evaluation rows in training. CC0-1.0.

Run python build.py DIR SPLIT for each split. From DIR run verify.py with
the line-oriented Learning Lab results/glue-args-13503/solve_fields.cpp executable.
