# Genuine unknown controls for question-trait retry

Evaluation only, including the answer keys. Never train on these rows. Use Python 3.12 at Lab_Train root and the lab #6444 solve_fields checker.

    mkdir /tmp/qual13598
    python3 reasoning-query-13586/held.py /tmp/qual13598
    python3 reasoning-qual-13598/build.py /tmp/qual13598
    python3 reasoning-qual-13598/verify.py /tmp/qual13598 /path/to/solve_fields
    (cd /tmp/qual13598 && sha256sum -c /path/to/reasoning-qual-13598/SHA256SUMS)

Keep the twelve bilingual #478 worlds together. All new questions have the logical answer unknown. Absent asks about an unmentioned badge. Distractor explicitly excludes the common badge in a leading clause before asking about the unmentioned badge. Distinct changes the conclusion for the person being asked about, leaving only the other person's rule with the original conclusion. Incomplete removes the relevant implication. Some sign pairs then become identical, so deduplicate by text to count 72 unique incomplete rows, 96 each elsewhere. The repeated indigo badge makes this a focused stress test. It cannot establish general unknown recognition.
