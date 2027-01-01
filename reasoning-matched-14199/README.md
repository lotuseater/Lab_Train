# Matched question headers, EN and UK

Development only. Six synthetic worlds with fixed Latin role names
and translated badge rules. Each has three versions changing one
fact to make the same question true, false or unknown. The other
person has an unrelated trait. Four header conditions per language
give 144 rows, 18 distinct formal records. Keep every rendering of
a world together. Never train on this development panel.

Plain has no header. Marks, repeat and four have equal byte length.
They add zero, one or four distinct Latin words to the question.
The bracketed labels are inert document metadata. The prompt still
changes, so their effect need not be due to candidate count alone.
Answer strings are canonical English labels in both languages.
Byte offsets and the formal representation follow Native Stage C.
Report extraction, exact formalization and generated answers separately.
Score triples only when all three edits are answered correctly.

Run make.py with Python 3.12 in an empty directory to regenerate
dev.jsonl.gz. SHA256 of the checked-in file is
1d626d6e232c092cd3500738c437e3c27a135d119ef002d0e2c18537411cb6b7.
The generator checks the two rule consequences and answer labels.
The synthetic examples are CC0-1.0.
