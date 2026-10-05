# Concepts

This page explains the ideas ProjectRecall is built on. No prior knowledge is assumed.

## The problem

You keep notes while you build things: what broke, how you fixed it, what you decided and why.
Months later you remember that you solved a problem but not where you wrote it down, or which
words you used. Plain text search (`grep`, Ctrl+F) only helps if you guess the exact words.

ProjectRecall finds the right paragraph even when your question is worded differently from
the note.

## Retrieval-augmented generation (RAG)

A language model such as Claude knows nothing about your private notes. RAG is the standard
way around that:

1. **Retrieve**: search a collection of documents for the passages most relevant to a question.
2. **Augment**: put those passages into the model's context.
3. **Generate**: the model answers using them.

ProjectRecall does step 1. Claude Code does steps 2 and 3. When Claude needs something from
your notes, it calls ProjectRecall's search tool, reads the passages that come back, and
answers from them.

## Chunks

Searching whole files is too coarse. A long notes file covers many topics, and returning all
of it buries the one useful paragraph. So each file is cut into **chunks**, short passages that
are indexed and returned on their own.

ProjectRecall cuts markdown at headings. Each chunk remembers the headings above it, called
its **breadcrumb**, for example `Rover > Bugs > Encoder drift`. The breadcrumb tells you (and
the search engine) what a paragraph is about even when the paragraph itself never says so.

## Two ways to search

### Keyword search (BM25)

Keyword search looks for chunks that contain the words in your question. **BM25** is the
standard formula for scoring them. A chunk scores higher when:

- it contains more of the question's words,
- those words are rare across the whole collection (a match on `resilver` says more than a
  match on `file`),
- the chunk is short, so the matching words make up more of it.

Keyword search is very fast and very precise for exact terms: function names, error messages,
product names. It fails when the question and the note use different words. A note that says
"certificates stopped renewing" will not match a question about "HTTPS certs" that "fail".

ProjectRecall uses **FTS5**, the full-text search engine built into SQLite, which has BM25
built in.

### Vector search (embeddings)

An **embedding model** turns a piece of text into a list of numbers, called a **vector**
(768 numbers for the model used here). The model is trained so that texts with similar
meaning get vectors that point in similar directions, whatever words they use.

To search, the question is embedded too, and the chunks whose vectors are closest to the
question's vector are returned. Closeness is measured with **cosine similarity**: 1 means the
same direction, 0 means unrelated.

Vector search handles paraphrases well. Its weakness is exact terms. A short query such as
`NUT` or `RON` carries little meaning for the model to work with, so the right chunk can end
up below loosely related ones.

ProjectRecall computes embeddings with `nomic-embed-text`, run locally by
[Ollama](https://ollama.com).

### Hybrid search

The two methods fail on different questions, so ProjectRecall runs both and merges the two
ranked lists. This is **hybrid search**. The merge uses **reciprocal rank fusion (RRF)**,
which looks only at the position of each chunk in each list, not at the raw scores. That
matters because BM25 scores and cosine similarities are on unrelated scales and cannot be
added directly.

[Retrieval](retrieval.md) covers the merge in detail.

## Model Context Protocol (MCP)

MCP is an open standard that lets an AI assistant call external tools. A program that offers
tools is an **MCP server**; the assistant's application is the **client**.

ProjectRecall is an MCP server with two tools:

- `search_notes`: run a hybrid search and return the matching chunks,
- `list_projects`: list which projects are indexed.

Claude Code starts the server as a child process and talks to it over **stdio** (standard
input and output). No network port is opened.

## Glossary

| Term | Meaning |
| --- | --- |
| Allowlist | The list of folders ProjectRecall is permitted to index. Nothing else is read. |
| BM25 | The standard scoring formula for keyword search. |
| Breadcrumb | The chain of headings above a chunk, such as `Project > Bugs > Crash`. |
| Chunk | A short passage of a file that is indexed and returned as one unit. |
| Corpus | The full collection of documents being searched. |
| Cosine similarity | A measure of how closely two vectors point in the same direction. |
| Embedding | The vector an embedding model produces for a piece of text. |
| FTS5 | SQLite's built-in full-text (keyword) search engine. |
| Golden set | Test questions with known correct answers, used to measure search quality. |
| hit@k | The share of test questions whose correct chunk appears in the top *k* results. |
| Hybrid search | Keyword search and vector search combined. |
| Index | The stored, searchable form of the corpus. Here, one SQLite file. |
| MCP | Model Context Protocol, a standard for giving AI assistants access to tools. |
| MRR | Mean reciprocal rank, a search quality score. See [Evaluation](evaluation.md). |
| Ollama | A program that runs AI models locally. |
| RAG | Retrieval-augmented generation: search first, then let a model answer from the results. |
| RRF | Reciprocal rank fusion, a way to merge ranked lists by position. |
| Source | One allowlisted folder, with a name such as `TrailCam`. |
| Vector | A list of numbers. Here, the output of the embedding model. |
