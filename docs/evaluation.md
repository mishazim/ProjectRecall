# Evaluation

"Does the search work?" needs a number, or every change to the ranking is guesswork. This
page explains how search quality is measured, what the current numbers are, and how far they
can be trusted.

## What is tested

The eval runs against `sample_corpus/`: six markdown files describing five invented projects
(a wildlife camera, a budgeting tool, a home server, a game and a transit map). The text is
made up for this purpose, so it can be published. Your real notes are never part of the eval.

`eval/golden.jsonl` holds 43 questions. Each line names the question, the file that answers
it, and a short piece of text the right chunk must contain:

```json
{"kind": "paraphrase", "q": "Why did HTTPS certs fail to renew?", "file": "homelab/notes/runbook.md", "contains": "port 80"}
{"kind": "keyword", "q": "DNS-01", "file": "homelab/notes/runbook.md", "contains": "Cloudflare plugin"}
```

There are two kinds of question, because the two search methods fail on different ones:

| Kind | Count | What it is | Tests |
| --- | --- | --- | --- |
| `paraphrase` | 28 | A natural question worded differently from the note | Whether search understands meaning |
| `keyword` | 15 | A short exact term from the note, such as a tool or function name | Whether search finds exact strings |

A search result is **correct** if it comes from the expected file and contains the expected
text.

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
scores 0.5, position 3 scores 0.33. An MRR of 0.97 means the right chunk is almost always
first.

hit@1 matters most here. An assistant reads the top results in order, and a wrong first
result can anchor its answer.

## Running it

Ollama must be running with `nomic-embed-text` pulled.

```
.venv\Scripts\python eval\run_eval.py
```

This indexes the sample corpus into a temporary folder, runs every question in each of the
three modes, prints a table, and writes `eval/results.json`. It never touches your private
index.

To compare fusion settings:

```
.venv\Scripts\python eval\sweep.py
```

## Current results

35 chunks, 43 questions.

| Mode | Questions | hit@1 | hit@3 | hit@5 | MRR@5 |
| --- | --- | --- | --- | --- | --- |
| BM25 | all | 74.4% | 79.1% | 83.7% | 0.774 |
| BM25 | paraphrase | 60.7% | 67.9% | 75.0% | 0.653 |
| BM25 | keyword | 100.0% | 100.0% | 100.0% | 1.000 |
| Vector | all | 90.7% | 97.7% | 97.7% | 0.938 |
| Vector | paraphrase | 92.9% | 100.0% | 100.0% | 0.958 |
| Vector | keyword | 86.7% | 93.3% | 93.3% | 0.900 |
| **Hybrid** | **all** | **95.3%** | **100.0%** | **100.0%** | **0.973** |
| Hybrid | paraphrase | 96.4% | 100.0% | 100.0% | 0.976 |
| Hybrid | keyword | 93.3% | 100.0% | 100.0% | 0.967 |

Reading the table:

- **BM25** is perfect on exact terms and weak on paraphrases, as expected.
- **Vector** search is strong on paraphrases and drops on exact terms.
- **Hybrid** is the best overall, and is the only mode that puts a correct chunk in the top
  three for every question.

A hybrid query takes about 20 ms once the embedding model is loaded. Nearly all of that is
embedding the question; the keyword search takes well under a millisecond.

## Limits of this eval

The numbers are useful for comparing settings against each other. They are not a promise of
how the search behaves on real notes.

- **The corpus is tiny.** With 35 chunks there are few wrong chunks to confuse the search.
  Real collections have thousands, including many near-duplicates.
- **43 questions is a small sample.** One question is worth 2.3 percentage points. Hybrid
  beats vector-only search by two questions overall.
- **The fusion settings were tuned on these same questions.** The hybrid row is therefore an
  optimistic estimate. A fair figure needs questions the settings were not tuned on.
- **One person wrote both the notes and the questions,** so the questions may be easier than
  what someone asks months later.
- **Keyword questions are easy at this size.** Each exact term appears in one chunk. In a
  larger corpus the same term turns up in many places.

## Adding questions

1. If needed, add or extend an invented note under `sample_corpus/`. Never copy text from
   real notes; the commit guard will block it, and the corpus is meant to be public.
2. Add a line to `eval/golden.jsonl` with `kind`, `q`, `file` (path ending, with forward
   slashes) and `contains` (text that appears in the right chunk and no other chunk of that
   file).
3. Run `eval\run_eval.py` and check the new question behaves as expected in `results.json`,
   which lists the missed questions for each mode.

Write the question before looking at what the search returns. Questions adjusted until they
pass measure nothing.
