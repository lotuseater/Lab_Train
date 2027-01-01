# Matched sign exposure for the bilingual reader

Use an unmodified m100 bank from reasoning-mix-13447/select_train.py at Lab_Train d018f11f8e2e8bb781f23fe461a0fc4e22437c35. In new scratch with DATA set to the checkout and BASE to the absolute m100 bank path, run

    python3 -B "$DATA/reasoning-sign-13488/balance.py" "$BASE"
    cp "$BASE"/{plain,cross,rotate,both,transfer}.jsonl.gz .

This produces one training bank with 1,024 distinct prompts and five unchanged evaluation panels. Do not append the result to m100. Only the 256 English background slots can change. Choose a replacement from the same official training source at each slot, without replacement. Match length in statements, positive and negative fact counts and conjunction count. Break ties by prompt digest after minimizing absolute cumulative unary sign imbalance. This uses only training annotations. Verify panel hashes and exclusions after selection.

The original 668 positive and 296 negative unary implications become 506 and 458. Both have 557 positive facts, 230 negative facts and 32 conjunctions in the background. Thirty of 256 background examples are unchanged in place. Vocabularies, individual tasks and wording frequencies can differ. This controls statement counts at each draw but cannot isolate sign alone. The first 768 bilingual rows are identical. Signed exposure is closer to equal without modifying any task answer. CPython 3.12, same gzip implementation as #454. Output compressed SHA256 72abc5b94e03c2864bc36f0ea85300a98bd2c15f78d57fcb3ac9b591a7a38df4.
