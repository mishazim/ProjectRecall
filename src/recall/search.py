"""Hybrid retrieval: BM25 (FTS5) and embedding similarity, merged by weighted reciprocal rank fusion."""
import re
import sqlite3
from dataclasses import dataclass

import numpy as np

# A chunk at 0-based rank r in a ranking adds weight / (RRF_K + r + 1) to its fused score.
# A small RRF_K keeps the top of each list decisive; with the usual 60, a chunk that is
# mediocre in both lists outscores one that is first in a single list.
RRF_K = 10
# Share of the fused score given to the vector ranking; BM25 gets the rest.
# Chosen with eval/sweep.py; see docs/retrieval.md.
VECTOR_WEIGHT = 0.8
# A query of at most SHORT_QUERY_WORDS content words is usually an exact-term lookup
# ("WireGuard MTU"), where the embedding has little to go on, so BM25 gets an equal say.
SHORT_QUERY_WORDS = 3
SHORT_QUERY_VECTOR_WEIGHT = 0.5
CANDIDATES = 30
STOPWORDS = set("a an and are as at be by did do does for from how i in is it my of on or that the "
                "this to was what when where which who why with".split())


@dataclass
class Hit:
    id: int
    source: str
    path: str
    heading: str
    line: int
    text: str
    score: float


def content_words(query: str) -> list[str]:
    return [t for t in re.findall(r"\w+", query.lower()) if t not in STOPWORDS]


def vector_weight_for(query: str) -> float:
    return SHORT_QUERY_VECTOR_WEIGHT if len(content_words(query)) <= SHORT_QUERY_WORDS else VECTOR_WEIGHT


def _bm25(con, query: str, n: int, source: str | None) -> list[int]:
    toks = content_words(query)
    if not toks:
        return []
    match = " OR ".join(f'"{t}"' for t in toks)
    sql = ("SELECT chunks.id FROM chunks_fts JOIN chunks ON chunks.id = chunks_fts.rowid "
           "WHERE chunks_fts MATCH ?")
    args: list = [match]
    if source:
        sql += " AND chunks.source = ?"
        args.append(source)
    sql += " ORDER BY bm25(chunks_fts) LIMIT ?"
    args.append(n)
    return [r[0] for r in con.execute(sql, args)]


def _vector(con, query: str, n: int, source: str | None, embed_fn) -> list[int]:
    sql, args = "SELECT id, vec FROM chunks WHERE vec IS NOT NULL", []
    if source:
        sql += " AND source = ?"
        args.append(source)
    rows = con.execute(sql, args).fetchall()
    if not rows:
        return []
    ids = np.array([r[0] for r in rows])
    mat = np.frombuffer(b"".join(r[1] for r in rows), dtype=np.float32).reshape(len(rows), -1)
    sims = mat @ embed_fn([query], "query")[0]
    return ids[np.argsort(-sims)[:n]].tolist()


def fuse(rankings: list[tuple[float, list[int]]], rrf_k: int = RRF_K) -> dict[int, float]:
    """Weighted reciprocal rank fusion of (weight, ranked chunk ids) pairs."""
    scores: dict[int, float] = {}
    for weight, ranking in rankings:
        for rank, cid in enumerate(ranking):
            scores[cid] = scores.get(cid, 0.0) + weight / (rrf_k + rank + 1)
    return scores


def search(con: sqlite3.Connection, query: str, k: int = 6, mode: str = "hybrid",
           source: str | None = None, embed_fn=None,
           vector_weight: float | None = None, rrf_k: int = RRF_K) -> list[Hit]:
    """mode: 'bm25', 'vector' or 'hybrid'. Vector modes need embed_fn.

    vector_weight=None picks the weight from the query's length; pass a number to force one.
    """
    if vector_weight is None:
        vector_weight = vector_weight_for(query)
    rankings = []
    if mode in ("bm25", "hybrid"):
        rankings.append((1.0 - vector_weight if mode == "hybrid" else 1.0,
                         _bm25(con, query, CANDIDATES, source)))
    if mode in ("vector", "hybrid"):
        rankings.append((vector_weight if mode == "hybrid" else 1.0,
                         _vector(con, query, CANDIDATES, source, embed_fn)))

    scores = fuse(rankings, rrf_k)
    top = sorted(scores, key=scores.get, reverse=True)[:k]

    hits = []
    for cid in top:
        row = con.execute("SELECT source, path, heading, line, text FROM chunks WHERE id=?", (cid,)).fetchone()
        hits.append(Hit(cid, *row, score=scores[cid]))
    return hits
