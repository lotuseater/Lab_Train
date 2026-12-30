# Paired lexical and pronoun reference tasks

Synthetic controlled English, public input-reader experiment. A single
query token selects a source. Return the person and attribute from that
source's report. Every document gets two questions with different answers.
Each TSV row contains query, person position, trait position, other person
position, other trait position, and document. Indices start at zero after
whitespace tokenization. Only query and document enter the reader.

Only train.tsv is eligible for training. Its 1536 documents mix direct
names, job titles, alternate occupational terms, declared pronouns and
combined references. The other files are correlated evaluation panels
with 128 documents each. Names of people and speakers are held out.
Traits, syntactic templates and the three pronouns are familiar.
The occupational pairs are interchangeable by convention in these
examples. Several are near-synonyms, not universal equivalents.

* name and alias ask for a speaker directly or via a title.
* synonym asks with the familiar alternate term. Reverse switches the
  surface forms of the query and title. Novel holds out both words
  of each pair entirely, without a definition.
* pronoun gives explicit local pronoun declarations. The reports
  use those pronouns in place of the speakers. No gender inference
  from a name is required. This is a constrained reference task.
* chain combines alternate terms with pronoun declarations. Swap
  exchanges the occupations without changing the queries or reports.
  Each target must change. Bare removes the report separator.

Run python3 prepare.py and python3 check.py here. The independent
readback uses the task's lexical conventions to validate all 7680
questions and checks the intervention. The lexical list is for data
construction and evaluation only. Do not pass it to the learner.

After the first experiment, confirm_ panels were added with the same
templates and vocabulary splits but new documents from seed 7570.
They are held for a second evaluation. The checker excludes any shared
document between confirmation and the original files.
