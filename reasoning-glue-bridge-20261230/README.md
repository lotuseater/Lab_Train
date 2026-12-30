# Glue bridge curriculum, 30 December

Synthetic English tasks. All labels and public development controls here are visible.
Never use this pack for blind qualification. No external dataset required.

Run `python3 prepare.py /tmp/bridge` for the two compressed bank splits and
a shuffled training-only replay file. Regenerate in this directory with
`python3 build.py && python3 replay.py`. PLAN.json pins the inputs and routes.
The preparation check rejects source drift and duplicate IDs or prompts.
Do not split paired worlds by individual questions.

* Stage A specialist, B2 input glue and C combined training share 72 native
  typed rows (counts, rules including unknown, total probability rounded to
  the engine's nearest ten percent), with 24 separate dev rows.
* Stage C text replay contains 1,984 rows. 360 cover matched ledgers,
  inverse comparisons, carries through 32 digits, inverses, symbolic equations,
  Boolean constraints and rare or empty conditional tables. 1,384 turn prior
  comparison, attachment, grammar and conjunction lessons into questions.
  240 are recursive arithmetic, logic and probability examples. Training text
  includes answers. Do not use it as inference input. Text replay alone gives
  no guarantee that the specialist receives gradients on these tasks.
* lessons/ preserves original teaching inputs from lab #5947 through #5997,
  including separate role and link labels, symbol teaching and operation tables.
  The standalone story and symbol readers can use them directly. aliases is new.
  history.json pins 33 earlier experiment directories by Git tree at a single
  lab revision, including task generators and controls. Use git rev-parse
  REV:PATH in the lab checkout to verify each tree. This is a provenance
  index. Earlier tests stay evaluation-only. New examples for older families
  are training counterparts, not copies of every historical prompt.
* Recursive reader transfer uses only 80 arithmetic examples with two or
  three leaves. Token labels 0/1/2/3 mean ignore, variable, product-like,
  sum-like. dev and challenge each have 432 questions in four variants per
  world, with disjoint variable names from train. Challenge randomizes operators,
  uses 4/8/11 leaves and changes wording. Independent read-once events only.
  Keys are separate. Never feed code, labels, response or text at evaluation.

For future families append a generator and explicit train route, paired group IDs
where appropriate, separate public evaluation files and independent answer checks.
Re-pin PLAN and rerun the lab entry points before requesting a production mix.
No running job is modified by preparing this pack.
