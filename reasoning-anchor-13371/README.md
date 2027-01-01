# Variable statement separators

Held-only synthetic English and Ukrainian tasks (CC0-1.0). Run python3 generate.py and sha256sum -c SHA256SUMS here. Run python3 check.py with sibling reasoning-fork-13320 available for overlap checks. The fork generator from #434 is reused with seed 13371 and new identifiers. All views share the same 16 worlds, two topologies and four edge configurations, hence 128 rows per file. Depth 3 or 5, repeated alphabet and established wording. These are new combinations, not new grammar.

* plain starts at the first content byte, then uses one space per statement.
* one includes one initial space and one per statement.
* wide includes three initial spaces and one per later statement.
* inside starts with one space and cycles one space, two spaces, newline plus space and tab plus two spaces at statement boundaries. The question retains its original separator.

Keep the exact byte offsets. Match by ID and use no world, topology, edit or answer metadata as a model input. Only statement boundaries and the prompt are visible to the reader. These panels are for evaluating a reader trained elsewhere. Do not add them to training.
