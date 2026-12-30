# Attributed person and trait pairs

Synthetic English input-reader tasks. Each document has two rows that
differ in the query speaker. Return the person and trait attributed to
that speaker. Speaker is a one-word query. Statements use controlled
English and punctuation is space separated. There are no real claims.

TSV without header: speaker, target person token index, target trait
index, alternative person index, alternative trait index, document.
Indices start at zero. Provide only speaker and document to the model.
Columns 2–3 are training targets in train.tsv. Columns 4–5 identify
the second query's answer for diagnostic use only. In three-report
documents, two speakers are sampled without replacement.

Train on train.tsv only (1,024 documents). Each test panel has 128
documents. All 18 panels are evaluation only. Do not train on those
files or count paired rows as independent trials. The same base scenes
recur with renamed people across name sets. Speakers and traits are
familiar. Known uses training names, new uses other four-letter names,
long uses other longer names.

* Forward and reverse use uniform person-first or trait-first descriptions.
* Within alternates description order, holding reporting-clause order fixed.
* Mixed also alternates speaker placement before and after the description.
* Gap inserts two adverbs into mixed statements.
* Three uses three mixed reports instead of two.

Run python3 prepare.py and python3 check.py in this folder. The check
regenerates all snapshots and independently decodes the rendered words
for both queries. The eval-only snapshots are public research controls.
Candidate input-glue material only, with no automatic training admission.

## Follow-up after the original screen

Run python3 variation.py after prepare.py and before check.py.
varied.tsv is an alternative training set with the same worlds and
0, 1 or 3 adverbs added before each description verb. Use it instead
of train.tsv for the length intervention. Files starting with confirm_
are evaluation only. They use a fresh scene seed. Their gap uses two
new adverbs. The independent check also verifies document disjointness
between training, screening and confirmation. Panels within a phase
are related, and both training arms intentionally share base documents.

## Repeated source stress test

Run python3 collision.py after variation.py and before check.py.
All 12 plain, fresh and repeat files are evaluation only. This is a
later challenge designed after the high confirmation scores with the
query shortcut. Two descriptions, new four-letter people, four orders.
Plain has familiar speakers. Fresh uses new speakers from the same
four-letter pool as the people but each query still matches once.
Repeat uses those very people as each other's speakers. Each query
then matches twice. Outputs refer to **token positions**, so pointing
at the right name in its capacity as a speaker does not earn credit
for selecting the person being described.
