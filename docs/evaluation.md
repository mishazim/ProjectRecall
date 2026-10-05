# Evaluation

"Does the search work?" needs a number, or every change to the ranking is guesswork. This
page explains how search quality is measured, what the current numbers are, and how far they
can be trusted.

## What is tested

The eval runs against `sample_corpus/`: 21 markdown files describing 16 invented projects.
The text is made up for this purpose, so it can be published. Your real notes are never part
of the eval.

The projects overlap on purpose. There are three machine-learning classifiers, two home
servers, two games, two live transit-style maps and several small web apps backed by SQLite.
Terms such as "backups", "ran out of memory", "gradient-boosted" and "Raspberry Pi" appear in
more than one project. A search that only gets the topic roughly right will return the wrong
project's chunk.

`eval/golden.jsonl` holds 158 questions. Each line names the question, the file that answers
it, and a short piece of text the right chunk must contain:

```json
{"split": "dev", "kind": "paraphrase", "q": "Why did HTTPS certs fail to renew?", "file": "homelab/notes/runbook.md", "contains": "port 80"}
{"split": "dev", "kind": "keyword", "q": "DNS-01", "file": "homelab/notes/runbook.md", "contains": "Cloudflare plugin"}
```

A search result is **correct** if it comes from the expected file and contains the expected
text.

### Two kinds of question

The two search methods fail on different questions, so both kinds are tested.

| Kind | Count | What it is | Tests |
| --- | --- | --- | --- |
| `paraphrase` | 105 | A natural question worded differently from the note | Whether search understands meaning |
| `keyword` | 53 | A short exact term from the note, such as a tool or function name | Whether search finds exact strings |

### Two splits

Ranking settings are chosen by trying many values and keeping what scores best. Settings
picked that way look better on the questions they were picked with than they do on new ones,
in the same way a student scores higher on a practice exam they have already seen. So the
questions are divided:

| Split | Count | Used for |
| --- | --- | --- |
| `dev` | 99 (63 paraphrase, 36 keyword) | Choosing settings. `eval/sweep.py` reads only these |
| `test` | 59 (42 paraphrase, 17 keyword) | Reporting. Looked at once, after the settings were fixed |

The split was not hand-picked. The 43 oldest questions had already been used for tuning, so
they are all `dev`. Each of the other 115 went to `test` if the first byte of the SHA-1 hash
of its text is even, and to `dev` otherwise. All 115 were written before any search was run
on them.

The test numbers are only trustworthy while the test split stays out of decisions. Changing
a setting because of a test result, then reporting the new test result, turns it into a
second dev split.

## The metrics

For each question the eval looks at the top five results and records the position of the
first correct one.

| Metric | Meaning |
| --- | --- |
| hit@1 | Share of questions whose first result is correct |
| hit@3 | Share with a correct result in the top three |
| hit@5 | Share with a correct result in the top five |
| MRR@5 | Mean reciprocal rank: the average of 1/position, counting 0 when nothing in the top five is correct |

MRR rewards putting the right chunk higher. Correct at position 1 scores 1.0, position 2
scores 0.5, position 3 scores 0.33.

hit@1 matters most here. An assistant reads the top results in order, and a wrong first
result can anchor its answer. hit@5 matters too: it says whether the answer was handed to the
assistant at all.

The eval also prints two things that put the headline number in context:

- a **95% interval** for hybrid hit@1 (a Wilson score interval). With a few dozen questions
  the measured percentage could easily have come out several points higher or lower; the
  interval shows that range.
- a **paired comparison**: on how many questions hybrid ranked the answer higher than another
  mode, lower, or the same. Two modes with similar averages can still differ question by
  question.

## Running it

Ollama must be running with `nomic-embed-text` pulled.

```
.venv\Scripts\python eval\run_eval.py
```

This indexes the sample corpus into a temporary folder, checks that every question has an
answer chunk, runs every question in each of the three modes, prints a table per split, and
writes `eval/results.json`. It never touches your private index.

```
.venv\Scripts\python eval\run_eval.py --check
.venv\Scripts\python eval\sweep.py
```

`--check` stops after verifying the questions, without running any search. `sweep.py`
compares fusion settings on the dev split.

## Current results

148 chunks. Settings: `k = 10`, vector weight 0.8, or 0.5 for queries of three content words
or fewer.

### Test split (held out, 59 questions)

| Mode | Questions | hit@1 | hit@3 | hit@5 | MRR@5 |
| --- | --- | --- | --- | --- | --- |
| BM25 | all | 67.8% | 78.0% | 84.7% | 0.735 |
| BM25 | paraphrase | 54.8% | 69.0% | 78.6% | 0.627 |
| BM25 | keyword | 100.0% | 100.0% | 100.0% | 1.000 |
| Vector | all | 88.1% | 96.6% | 98.3% | 0.921 |
| Vector | paraphrase | 85.7% | 97.6% | 100.0% | 0.913 |
| Vector | keyword | 94.1% | 94.1% | 94.1% | 0.941 |
| **Hybrid** | **all** | **91.5%** | **96.6%** | **100.0%** | **0.943** |
| Hybrid | paraphrase | 88.1% | 95.2% | 100.0% | 0.919 |
| Hybrid | keyword | 100.0% | 100.0% | 100.0% | 1.000 |

- Hybrid hit@1 is 91.5% (54 of 59), with a 95% interval of 81.6% to 96.3%.
- Hybrid against BM25: better on 19 questions, worse on none.
- Hybrid against vector: better on 2 questions, worse on 2, the same on 55.

### Dev split (used for tuning, 99 questions)

| Mode | Questions | hit@1 | hit@3 | hit@5 | MRR@5 |
| --- | --- | --- | --- | --- | --- |
| BM25 | all | 67.7% | 77.8% | 80.8% | 0.728 |
| Vector | all | 77.8% | 93.9% | 94.9% | 0.858 |
| Hybrid | all | 86.9% | 98.0% | 99.0% | 0.920 |
| Hybrid | paraphrase | 81.0% | 96.8% | 98.4% | 0.881 |
| Hybrid | keyword | 97.2% | 100.0% | 100.0% | 0.986 |

Hybrid against vector on dev: better on 14 questions, worse on 5.

### What the results say

- **Hybrid is clearly better than keyword search alone.** It wins 19 to 0 on the test split.
- **Hybrid always surfaces the answer.** It is the only mode with the right chunk in the top
  five for every test question.
- **Hybrid is not shown to beat vector search on the test split.** Its averages are higher
  (91.5% against 88.1% hit@1, two questions), but question by question the two modes come
  out 2 to 2. On the dev split the gap is larger, which is partly real and partly the effect
  of tuning on those questions.
- **Exact-term queries are where hybrid is safest.** It gets all 17 right on test, where
  vector search misses one entirely.
- **The test questions turned out easier for vector search than the dev questions** (88.1%
  against 77.8%). The split was made by hash, so this is chance, and it is a reminder of how
  much a 59-question sample can move.

A hybrid query takes about 20 ms once the embedding model is loaded. Nearly all of that is
embedding the question; the keyword search takes well under a millisecond.

## Limits of this eval

- **The corpus is still small.** 148 chunks is enough to contain confusable passages, but a
  real collection has thousands.
- **59 test questions is a small sample.** One question is worth 1.7 percentage points, and
  the interval on the headline number spans about 15 points.
- **One author wrote the notes and the questions,** knowing the answers. Questions asked
  months later, half-remembering, are likely harder.
- **Question style is uniform.** Exact-term queries are all short and paraphrased questions
  mostly long. The short-query rule benefits from that regularity. See
  [Retrieval](retrieval.md#how-the-settings-were-chosen).
- **Invented notes are tidier than real ones.** Every fact sits in one clearly headed
  section. Real notes repeat themselves, contradict older entries and bury facts in long
  lists.

## Adding questions

1. If needed, add or extend an invented note under `sample_corpus/`, and list any new project
   in `sample_corpus/config.toml`. Never copy text from real notes; the commit guard will
   block it, and the corpus is meant to be public.
2. Write the question before looking at what the search returns for it. Questions adjusted
   until they pass measure nothing.
3. Add a line to `eval/golden.jsonl` with `split`, `kind`, `q`, `file` (path ending, with
   forward slashes) and `contains`. The `contains` text must sit on a single line of the
   note and appear only in the right chunk of that file.
4. Choose the split by the hash rule above, so that it is not a judgement call.
5. Run `eval\run_eval.py --check` to confirm the answer chunk exists.
