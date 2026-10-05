# ProjectRecall

Local retrieval over your own project notes, served to Claude Code as an MCP server.
Ask "how did I fix that crash?" and get the paragraph you wrote months ago, with its file and line.

## How it works

1. **Index** — markdown files in allowlisted folders are split by heading, so every chunk keeps
   its breadcrumb (`Project > Bugs > Encoder drift`).
2. **Embed** — chunks are embedded on your machine with `nomic-embed-text` through Ollama.
3. **Store** — one SQLite file holds the text, an FTS5 keyword index and the vectors.
4. **Search** — BM25 and vector rankings are merged with weighted reciprocal rank fusion.
5. **Serve** — an MCP server over stdio exposes `search_notes` and `list_projects`.

New to search or RAG? Start with the [documentation](docs/README.md): concepts, usage,
architecture, retrieval, evaluation and privacy, written for readers without a background
in any of them.

## Privacy model

The repository contains code and an invented sample corpus only.

- The index and the real config live in `%LOCALAPPDATA%\ProjectRecall`, outside the repository.
- Indexing is allowlist-only, and files that look like secrets (`.env*`, `*.key`, ...) are always skipped.
- Embeddings are computed locally; no hosted embedding API or vector database is used.
- The server speaks stdio only and opens no network port.
- A pre-commit guard blocks database files and any staged line that matches a privately indexed note.

Retrieved snippets do become part of the conversation with whichever MCP client asks for them.

## Setup

```
py -3.11 -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
ollama pull nomic-embed-text
git config core.hooksPath .githooks

.venv\Scripts\recall init      # creates the config; add your folders to it
.venv\Scripts\recall index
.venv\Scripts\recall search "why did training crash"
```

Register with Claude Code:

```
claude mcp add --scope user project-recall -- <repo>\.venv\Scripts\python.exe -m recall.server
```

## Evaluation

`python eval/run_eval.py` indexes `sample_corpus/` (five invented projects, 35 chunks) and scores
43 questions from `eval/golden.jsonl`: 28 paraphrased questions and 15 exact-term queries. A
question is answered at rank *r* if the *r*-th chunk comes from the expected file and contains
the expected text.

| Mode | hit@1 | hit@3 | hit@5 | MRR@5 |
| --- | --- | --- | --- | --- |
| BM25 | 74.4% | 79.1% | 83.7% | 0.774 |
| Vector | 90.7% | 97.7% | 97.7% | 0.938 |
| Hybrid (weighted RRF) | 95.3% | 100.0% | 100.0% | 0.973 |

BM25 is perfect on exact terms and weak on paraphrases (60.7% hit@1); vector search is the
reverse (86.7% hit@1 on exact terms). The hybrid weights the vector ranking at 0.8 with an RRF
constant of 10. Plain RRF (equal weights, k = 60) scored 83.7% hit@1 on the same questions,
below vector search alone.

The fusion settings were tuned on these same 43 questions with `eval/sweep.py`, and the corpus
is small, so read the hybrid row as an upper estimate. See
[docs/retrieval.md](docs/retrieval.md) and [docs/evaluation.md](docs/evaluation.md).

## Tests

```
.venv\Scripts\python -m pytest
```
