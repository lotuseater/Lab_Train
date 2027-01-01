# Ukrainian signed conditionals

Original synthetic CC0-1.0 training examples and CC0-1.0 development paraphrases of the matched badge tasks. Run python generate.py and python cross.py here with Python 3.11 or later. UTF-8 byte offsets, Native logic JSONL.

* train.jsonl.gz contains 128 single-rule examples in 32 groups with both labels and two frames. Keep each group together. These are inputs for fitting a narrow polarity prior and candidates for future training, with no unknown cases or standalone balance guarantee.
* cross.jsonl.gz contains 36 **development only** prompts from the Ukrainian plain subset of #562 and its #564 reversal. Fact, question and dependencies are preserved. The frame and connector appear together only at evaluation. Keep all variants of these six worlds together outside training. These are correlated diagnostics informed by known errors, never a blind test.

No changes to training manifests or active jobs.
