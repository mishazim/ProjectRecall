# Architecture

This page describes how the code is organized and what happens when you index notes and when
you search them. For the vocabulary, see [Concepts](concepts.md).

## Layout

```
ProjectRecall/
├── src/recall/         the package
│   ├── config.py       where private state lives; which folders and files may be indexed
│   ├── chunker.py      splits markdown into chunks with heading breadcrumbs
│   ├── embed.py        asks the local Ollama model for embeddings
│   ├── store.py        SQLite schema and helpers
│   ├── indexer.py      keeps the index in line with the files on disk
│   ├── search.py       BM25, vector search, and the fusion of the two
│   ├── server.py       MCP server exposing search to Claude Code
│   ├── cli.py          the `recall` command
│   └── guard.py        pre-commit check for private content
├── eval/               search-quality measurement on the sample corpus
├── sample_corpus/      sixteen invented projects, safe to publish
├── tests/              unit tests
├── docs/               this documentation
└── .githooks/          the pre-commit hook that runs the guard
```

Two files are deliberately not in the repository. They live in `%LOCALAPPDATA%\ProjectRecall`:

| File | Contents |
| --- | --- |
| `config.toml` | Your allowlist of folders |
| `index.db` | The index: your notes' text, the keyword index, the vectors |

## Modules and their dependencies

```mermaid
flowchart TD
    cli[cli.py] --> indexer[indexer.py]
    cli --> search[search.py]
    cli --> guard[guard.py]
    server[server.py] --> search
    indexer --> chunker[chunker.py]
    indexer --> store[store.py]
    indexer --> config
    cli --> store
    server --> store
    guard --> store
    cli --> config[config.py]
    server --> config
    guard --> config
    cli --> embed[embed.py]
    server --> embed
```

`indexer.py` and `search.py` never import `embed.py`. They take the embedding function as an
argument. That keeps them testable without Ollama: the unit tests index and search with no
embedding function at all, and the fusion logic is tested on plain lists of numbers.

## The index

The index is a single SQLite file with four tables.

| Table | One row per | Columns |
| --- | --- | --- |
| `files` | indexed file | `id`, `source`, `path`, `sha` (hash of the file's contents) |
| `chunks` | chunk | `id`, `file_id`, `source`, `path`, `heading` (breadcrumb), `line`, `text`, `vec` |
| `chunks_fts` | chunk | `heading`, `text`. An FTS5 keyword index; its `rowid` equals `chunks.id` |
| `line_hashes` | long line of a private file | `file_id`, `hash`. Used only by the commit guard |

`vec` holds the chunk's embedding as raw 32-bit floats, already scaled to length 1. With unit
vectors, cosine similarity is a plain dot product.

There is no separate vector database. For a personal notes collection (thousands of chunks,
not millions) comparing the query against every vector takes a few milliseconds, so a
specialized index would add a dependency without a noticeable gain.

## Indexing

`recall index` calls `indexer.build`, which makes the index match the files on disk.

```mermaid
flowchart TD
    start([recall index]) --> walk["Walk each allowlisted folder<br/>(config.py applies the skip rules)"]
    walk --> hash["Hash the file's contents"]
    hash --> same{"Same hash as<br/>last time?"}
    same -- yes --> skip["Skip the file"]
    same -- no --> drop["Delete the file's old rows, if any"]
    drop --> chunk["Split into chunks (chunker.py)"]
    chunk --> emb["Embed every chunk (embed.py)"]
    emb --> write["Write rows to chunks and chunks_fts"]
    write --> lh["Private source: store line hashes"]
    skip --> purge
    lh --> purge["After all files: delete rows for files<br/>that no longer exist or are no longer allowed"]
```

### How a file is chunked

`chunker.chunk_markdown` reads the file line by line.

- A heading line starts a new chunk and updates the breadcrumb. A level-2 heading replaces
  the previous level-2 heading and everything nested under it.
- The heading line itself is not part of the chunk's text. It is stored in the `heading`
  column.
- Lines inside a fenced code block are never treated as headings, so a `# comment` in a shell
  snippet does not split the chunk.
- A long section is split at the first blank line after 1,200 characters. If no blank line
  turns up, it is split anyway at 2,400 characters.
- Text before the first heading becomes a chunk with an empty breadcrumb.
- Each chunk records the line number where it starts, so results can point to `file:line`.

### What gets embedded

The embedding input is not the bare chunk text. It is:

```
<source name> / <file path relative to the source> / <breadcrumb>
<chunk text>
```

A paragraph that says only "switching to a streaming parse fixed that" means little alone.
With the project name and headings in front, the vector also reflects where the paragraph
sits.

`nomic-embed-text` expects a task prefix, so `embed.py` adds `search_document: ` to chunks
and `search_query: ` to questions.

## Searching

Both the CLI and the MCP server call `search.search`.

```mermaid
flowchart TD
    q([Question]) --> kw["BM25: top 30 chunks by keyword match"]
    q --> eq["Embed the question"]
    eq --> vs["Vector: top 30 chunks by cosine similarity"]
    kw --> fuse["Weighted reciprocal rank fusion<br/>(weights depend on query length)"]
    vs --> fuse
    fuse --> top["Take the best k"]
    top --> out["Return source, path, line, breadcrumb, text"]
```

[Retrieval](retrieval.md) explains each box.

## The MCP server

`server.py` defines the two tools with the MCP Python SDK and runs over stdio. Each tool call
opens the index, runs one search, and formats the hits as text:

```
[<source>] <path>:<line>
<breadcrumb>

<chunk text>
```

If Ollama cannot be reached, `search_notes` falls back to keyword-only search and says so in
its first line, so the assistant still gets an answer.

## The commit guard

`guard.py` runs as a pre-commit hook. It reads the staged changes and refuses the commit if a
database file is staged, or if any added line matches a line from a privately indexed note.
[Privacy](privacy.md) covers it in full.

## Tests

`tests/test_core.py` covers chunking and breadcrumbs, secret-file skipping, incremental
indexing, keyword search, the fusion arithmetic, the short-query rule, and the commit guard. None of the tests need
Ollama.

```
.venv\Scripts\python -m pytest
```
