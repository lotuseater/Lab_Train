# Resolving a speaker by occupation

Synthetic controlled English for testing input glue. Two introductory
sentences map roles to speakers. Two reports describe different people.
Return the token positions of the person and attribute reported by the
source specified by the query word. Use only the first and last TSV
columns as inputs. The intervening four integers are zero-based indices
of the target person, target attribute, alternative person and alternative
attribute. The last two are diagnostics only. Each document has two
adjacent queries with different answers.

Only train.tsv is a candidate for training (1024 documents, direct or
occupational queries). All remaining files are evaluation only, 192
documents each. Known uses familiar words in new documents. The other
panels use held speakers, occupations and longer person names with
familiar attributes. Alias and direct use the same documents. Swap keeps
the same queries and reports as alias and exchanges the occupations, so
every target changes. Period, comma and blank vary the separator between
reports. Blank is a punctuation-deletion stress test. Gap inserts
two new words before the occupation. The panels are matched and should
not be counted as independent samples.

Run python3 prepare.py then python3 check.py. The checker re-reads the
surface text, resolves each occupation and checks the paired answers,
swaps and train separation. No external or private data.
