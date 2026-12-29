# Long counting supplement (BOARD 11092)

Formal Stage A opt-in data, not a default change or model result. The generator uses the same c_start, c_give, c_find, c_lose and q_count wire as w72-longmix. Each problem is an ordinary inventory ledger with two initial stocks and a sequence of target-changing updates; the answer is 0–60. Balance six answer bands at every length (intentional coverage, not natural frequencies).

- train: 4,608 distinct worlds, 384 per total statement length 17–28 (15–26 updates).
- dev: 768 independent worlds, 96 per length 17–24.
- held: 1,152 independent worlds, 144 per length 25–32; report lengths 25–28 (within training range) separately from 29–32 (extrapolation).
- The original pinned longmix long2 (18–24 statements) and eight old control files stay untouched; the new splits exclude normalized prompt and name/item-independent operation structure duplicates with all retrieved controls. The existing longmix count train is documented at <=16 statements; the full old compressed train was unavailable from the connector, so no byte-level full-train scan is claimed.
- Every example has at least three operation kinds; the first-eight-update shortcut, initial stock and last amount are incorrect by construction. This enriches long-dependency coverage, not proof of generalization. Separate inputs/keys for scoring; no dev/held row in training.
- Independent formal-wire signed sum and English text inventory replay verified all 6,528 answers and record/byte offsets, nonnegative stocks, unique canonical record signatures, and old-control exclusion. Rebuild produced identical gzip bytes. Source control digests are in MANIFEST.json. No native model run or tokenizer/architecture qualification yet.

Rebuild: retrieve the exact eight pinned control gzip files from the longmix data directory into SOURCE, then:
`python build.py --source SOURCE --out data`
`python verify.py --source SOURCE --out data > data/VERIFICATION.json`

For the first specialist screen, use the original longmix training and a single controlled supplement mix at matched update budget; read original long2 counting unchanged, new dev, held 25–28 and 29–32, ordinary controls (including logic and ahead). Report per-length and answer-band cells. Do not confuse more exposure with architecture improvement.
