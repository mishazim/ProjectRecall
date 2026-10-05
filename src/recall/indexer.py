"""Incremental indexing: only new or changed files are re-chunked and re-embedded."""
import hashlib
import sqlite3

from .chunker import chunk_markdown
from .config import Config
from .store import delete_file, line_hash


def build(cfg: Config, con: sqlite3.Connection, embed_fn=None) -> dict:
    """Sync the index with the configured sources. embed_fn=None skips vectors."""
    stats = {"indexed": 0, "unchanged": 0, "removed": 0, "chunks": 0}
    known = {path: (fid, sha) for fid, path, sha in con.execute("SELECT id, path, sha FROM files")}
    seen = set()

    for src in cfg.sources:
        for p in src.files():
            path = str(p)
            seen.add(path)
            text = p.read_text(encoding="utf-8", errors="replace")
            sha = hashlib.sha1(text.encode()).hexdigest()
            if path in known:
                if known[path][1] == sha:
                    stats["unchanged"] += 1
                    continue
                delete_file(con, known[path][0])

            chunks = chunk_markdown(text)
            rel = p.relative_to(src.path).as_posix()
            vecs = None
            if embed_fn and chunks:
                vecs = embed_fn([f"{src.name} / {rel} / {c.heading}\n{c.text}" for c in chunks], "document")

            fid = con.execute("INSERT INTO files(source, path, sha) VALUES (?,?,?)", (src.name, path, sha)).lastrowid
            for i, c in enumerate(chunks):
                cid = con.execute(
                    "INSERT INTO chunks(file_id, source, path, heading, line, text, vec) VALUES (?,?,?,?,?,?,?)",
                    (fid, src.name, path, c.heading, c.line, c.text, vecs[i].tobytes() if vecs is not None else None),
                ).lastrowid
                con.execute("INSERT INTO chunks_fts(rowid, heading, text) VALUES (?,?,?)", (cid, c.heading, c.text))
            if not src.public:
                hashes = {h for h in map(line_hash, text.splitlines()) if h}
                con.executemany("INSERT INTO line_hashes VALUES (?,?)", [(fid, h) for h in hashes])
            stats["indexed"] += 1
            stats["chunks"] += len(chunks)
            con.commit()

    for path, (fid, _) in known.items():
        if path not in seen:
            delete_file(con, fid)
            stats["removed"] += 1
    con.commit()
    return stats
