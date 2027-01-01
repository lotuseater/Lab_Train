# Independent question and implication changes

Board 13564. Train-only alternatives for a CPU B2 comparison. Run from the Lab_Train root with Python 3.12 and two fresh output directories. solve_fields is the lab #6444 checker compiled against formal_engine.cpp.

    python3 -B reasoning-mix-13447/select_train.py /tmp/base13564
    python3 reasoning-cross-13564/build.py /tmp/base13564/train.jsonl.gz /tmp/arms13564
    python3 reasoning-cross-13564/verify.py /tmp/base13564/train.jsonl.gz /tmp/arms13564 /path/to/solve_fields
    (cd /tmp/arms13564 && sha256sum -c /path/to/reasoning-cross-13564/SHA256SUMS)

Use one of control or joint as train.jsonl.gz. Keep probe.jsonl.gz exclusively for evaluation. Neither arm is an additional source to stack onto the original bank. The generator pins m100 by digest and reconstructs all rows. Do not route probe to any training role.

Both arms replace the same 384 unary rows of #458 and keep 384 fact cases and 256 background records at the same indices. Each replacement contains two named subjects with distinct facts. Each fact entails a signed conclusion about the same goal via its own rule. The 48 underlying worlds share the same statement order and vocabulary across arms. Within each language each world contributes a two-by-two grid.

* Control fixes the queried subject and independently varies both signs.
* Joint fixes the second sign and independently varies the first sign and the queried subject. Changing the first sign must change one subject's answer while preserving the other's. Swapping the subject can preserve or change the answer.

Each arm has 192 true and 192 false replacement targets. Order is randomized once per world. The comparison trades some second-rule sign variation for question variation. The treatments have identical replay dosage but different within-world coverage. Native B2 samples individual rows, with no paired loss or forced co-batching.

The probe contains 12 separate worlds with 96 English and Ukrainian views. Its six names occur in neither training arm. It uses familiar templates and shared trait vocabulary, so only the existing transfer split tests unfamiliar phrasing. No W72 edits or #415–417 inputs are used for training. Records are synthetic. Group evaluation by world across all eight views. Results are research controls pending qualification.
