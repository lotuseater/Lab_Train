# Independent wording and position controls for the bilingual reader

Materialize in an empty working directory with Python 3.10+ and assertions. Set SRC to the absolute path of this directory.

    python3 "$SRC/build.py"
    sha256sum -c "$SRC/SHA256SUMS"

Use one *_fit.jsonl.gz as train.jsonl.gz per diagnostic run. All other files are evaluation only. The source split tags of the four internal probes are inherited from train because this is a local development split. Never glob all the outputs into training. The fitted banks already contain subsets of the existing polarity source and refresh training rows, so appending them to those banks would duplicate examples.

The three digits of mPFR select position rotation P, varied fact wording F and varied rule wording R. For example m110 rotates and varies facts while retaining plain rules. Each combination uses the same example order, world IDs, answers and signed operations. Rotations keep clause bytes intact and reorder the formal records in parallel. The original bilingual verifier checks the resulting roles and answer. Fact contrasts change the positive wording in the fact-only family. Rule contrasts change rule wording in the implication family while both context facts stay fixed. This separates the two interventions, but does not test all combinations of wording inside a single sentence.

The first 768 rows use the same 192 worlds as lab #6418. The 24 withheld worlds have 96 examples in each of plain, cross, rotate and both, with 308 distinct prompts across the four views. n010 and n110 contain just the 768 rows and serve as matched background controls.

Each m bank then includes the same 256 English W72 examples with 6–8 statements, from the pinned refresh train file with explicit training labels, ordered by the SHA256 of prompt bytes. The transfer file contains the 86 unchanged W72 words logic records. It shares all 60 names and primary traits with the background but no operation–template keys. The script checks prompt and sorted declaration overlap, including the query. No formal solver or held answer participates in sampling. The files are reproducible views of existing sources, with no new independent world count. Gzip hashes were generated with CPython 3.12 and may depend on zlib version.

## Fresh reader default

For the bilingual reader experiment, run the following in a parent directory with a new output name.

    python3 "$SRC/select_train.py" fresh

This selects m100 (rotated plain facts and plain rules with background) and writes train.jsonl.gz, the five separate evaluation splits and selection.json with hashes. The unselected fits stay in temporary scratch. Use --facts varied to vary fact wording. Rotation is automatic for plain rules. With --rules varied the selector keeps original order, because rotating those cases could hurt later rule reads. Both --position original and --position rotated are explicit overrides. Use python3 -B "$SRC/test_selection.py" for the full policy matrix. Exact archive hash checks require compatible compression.

On two long tiny B2 starts with plain wording, rotation improved distinct full parses from 159 to 173 and 143 to 152 of 308. On the mixed fact-wording runs with plain rules the corresponding gains were 168 to 171 and 157 to 168, with rule-bearing totals tied across the two starts. Scope is this fresh 1,024-row recipe only. Keep the original paired controls, pinned production banks and held order fixed. W72 complete transfer was zero in these comparisons.
