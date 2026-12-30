# Tighter replay control for the same rare groups

BOARD 11639 asks to match realized labels and compute. This alternate selection keeps all 40 previously selected concise rows and their assigned slots. It rematches only ordinary controls, preserving the same language and answer token count in every slot, with distinct control groups and the same near-compare exclusions. Native local retained answer totals remain 518/518. Prompt totals tighten to **2,210 / 2,227**, previously 4,406 / 2,227. The sum of absolute matched prompt differences is 125, so total balance does not imply identical per-update compute.

A maximum matching within the allowed full-context control pool finds 16/40 exact prompt-and-answer length matches on these fixed concise rows. With no more than one control row per group, the manifest declares a separate balanced exact-length subset of 12 slots (six English and six Ukrainian). Use the full near-length-matched roster for the 40-group screen, or predeclare the smaller 12-slot exact-length sensitivity comparison. Do not interpret the latter as the original 40-group dose.

Build with `python -B same_length.py LAYOUT_512 COMBINED_EXCLUSIONS | cmp - data/TIGHT-MATCH.json`. The pinned layout is the #388 512-token audit. Report realized draws, CE and compute when the opt-in sampler is qualified. No active sampler change is included.
