# W72 read twin: shuffle_reassign control (evaluation, board 10980/10988)

**Evaluation only; never train or tune on these held files.** A catalog read twin of w72 (formal-v1-w72-ctl-shufreassign):
train, digits, held_all, other, WORDINGS.json and shown are w72's files byte for byte (same git blobs), so a
w72-trained glue reads this bank at fixed weights. dev, words and long are the `shuffle_reassign` arm of
`../w72-order-binding-controls/` (Hope, board 10980), byte for byte; its README gives what each arm changes,
how rows join their w72 source (paired_source_id) and how to score them. Do not compare their means with
w72's full 256-row means.
