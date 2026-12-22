# Formal-answer reasoning bank · 22 December 2026

Questions on logic, looking ahead with chances, and counting. Each one comes with its worked answer, its formal statements and the exact answer. The statements are the targets for teaching a specialist's input glue (formaliser) to turn a problem into a formal graph. They are also the text that the formal-answer arm writes for the exact engine (Learning Lab #440, review 21; the organic specialist plan, `tools/lab-nn/docs/ORGANIC-FORMAL-SPECIALIST.md`).

| Split | Rows | What it is |
|---|---:|---|
| `train` | 20,000 | Seed 0's training questions, taught sizes and wordings |
| `shown` | 8 | Seed 0's first lessons (they are also the first 8 train rows, as in the runner's bank) |
| `dev` | 256 | Taught sizes and wordings; the same for every seed |
| `words` | 256 | Held-out wordings |
| `long` | 256 | Larger problems than taught (lessons' long sizes) |

Subjects are interleaved: logic, ahead, counts (about a third each).

## A row

```json
{"subject": "logic", "prompt": "It is a fact that Levan is not thrifty. ... Is it true, false or unknown that Levan is wiry?\nAnswer:",
 "formal": " r_not(Levan, thrifty); r_ifnot(thrifty, wiry); ...; q_logic(Levan, wiry) => false.",
 "answer": "false", "worked": "...",
 "statements": [["r_not", {"who": "Levan", "trait": "thrifty"}], ...], "question": ["q_logic", {"who": "Levan", "trait": "wiry"}]}
```

`statement_ends` gives, for each statement, the character offset where its sentence ends in the prompt (end-exclusive), and `question_end` does the same for the question. These are the places where a working memory writes a statement node, which stage B of the organic plan aligns with the statements (`labnn/torch_formal_alignment.h`). A wording may hold a full stop or a question mark inside one statement (for example "... no longer belong to Zofia? 1."), so the ends come from the recorded sentences and not from punctuation. They were added on 22 Dec; every other field is byte-identical to the first build.

The slot names and fields are lessons.py's `SLOTS`. The Lab's C++ compiler (`formal_bridge.h`: `compile_logic`, `compile_chances`, `compile_counts`) turns the statements into a typed `FormalGraph` (variables, factors, query), and `solve_horn` / `solve_binary` / `solve_int` answer it.

## How it is made, and checks

- `build.py` draws every row with the Lab's `glue-net/code/formal.py` (`formal.draw`), which runs lessons.py's own generators and records each sentence's slot. No text is parsed or written here. The sentences come from lessons' wordings, whose writer is recorded in `MANIFEST.json` (`deepseek-v4.1-flash`; lessons.py refuses a writer barred from writing training text). The formal text comes from `formal.serialize`. Licence: Lab-generated.
- Every row passes `formal.check` (well-formed, consistent) and `formal.grounded` (every name and trait occurs in the prompt).
- The Lab's C++ exact engine (`labnn/reasoning/formal_engine.h`, `tests/test_formal_engine.cpp` file mode) gives each row's answer from its statements: **20,776 of 20,776 right**.
- Evaluation and training share no prompt; no split has a repeated prompt. Rows are deduplicated by prompt text. The runner's bank (`formal.bank`) deduplicates by prompt tokens, so the two hold the same questions.
- `MANIFEST.json` pins the Lab commit, the SHA-256 of `formal.py`, `lessons.py` and `wordings.json`, and each file's uncompressed SHA-256.

Rebuild and test:

```sh
python build.py --lab /path/to/probabilistic-learning-lab --out data
LAB=/path/to/probabilistic-learning-lab python test_build.py
```

## Use

- **Formaliser targets:** `statements` and `question` for every sentence of `prompt`, in order. An input-glue auxiliary loss can supervise slot types, fields and the query.
- **Formal-answer arm (F) and its control (W):** the Lab's glue-net worlds `formal` and `formal-worked` draw the same questions in the runner. This export is the same data as text, for other runners and for checking.
- **Length generalisation:** `long` holds larger problems than any training row.
