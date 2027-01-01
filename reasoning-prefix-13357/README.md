# First token controls

Held only. Synthetic CC0 EN/UK prompt variants from #434 and #435. Run python3 generate.py .. here with the sibling data folders available. Each of seven files holds the same 160 tasks. The first 64 are the unpadded first-position factorial probes. The other 96 are rows 16 through 23 in each of the twelve fork panels in shared/independent, dev/long, original/cut/reroute order. No new independent worlds. IDs coincide across files by design. Match by row and ID, ignoring source pair indices in this subset.

Apply exactly the indicated whitespace before the entire prompt and shift all statement and question byte ends. Do not trim. The conditions are bare, one ASCII space, tab, LF, two spaces, LF then space and space then LF. Input only the prompt and normal boundaries to the reader. No inclusion in any training manifest. For a B2 evaluation copy the original #434 train/train.jsonl.gz into a separate working directory with these files. Load a frozen reader.
