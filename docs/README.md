# ProjectRecall documentation

ProjectRecall is a search engine for your own project notes. It runs on your machine and
plugs into Claude Code, so an assistant can look up what you wrote months ago and cite the
file and line.

These pages assume no background in search or machine learning.

| Read this | If you want to |
| --- | --- |
| [Concepts](concepts.md) | Learn the ideas and vocabulary: RAG, chunks, embeddings, BM25, hybrid search, MCP |
| [Usage](usage.md) | Install it, point it at your folders, search, and fix common problems |
| [Architecture](architecture.md) | See how the code is organized and what happens during indexing and search |
| [Retrieval](retrieval.md) | Understand how results are ranked and why the fusion settings are what they are |
| [Evaluation](evaluation.md) | Measure search quality, read the results, and add test questions |
| [Privacy](privacy.md) | Know exactly what stays on your machine and what protects the repository |

New to the topic? Read Concepts, then Architecture. Just want to use it? Read Usage.

## The project in one picture

```mermaid
flowchart LR
    notes["Your markdown notes<br/>(allowlisted folders)"] --> indexer["recall index"]
    indexer --> db[("index.db<br/>text + keyword index + vectors")]
    ollama["Ollama<br/>nomic-embed-text"] -. embeddings .-> indexer
    question["Question"] --> search["Hybrid search"]
    db --> search
    ollama -. query embedding .-> search
    search --> cli["recall search"]
    search --> mcp["MCP server"] --> claude["Claude Code"]
```

Everything in the picture except Claude Code runs locally.
