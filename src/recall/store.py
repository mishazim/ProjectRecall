"""SQLite store: chunk text, FTS5 keyword index, embedding vectors, and line hashes."""
import hashlib
import re
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY, source TEXT, path TEXT UNIQUE, sha TEXT);
CREATE TABLE IF NOT EXISTS chunks(
    id INTEGER PRIMARY KEY, file_id INTEGER, source TEXT, path TEXT,
    heading TEXT, line INTEGER, text TEXT, vec BLOB);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(heading, text);
CREATE TABLE IF NOT EXISTS line_hashes(file_id INTEGER, hash TEXT);
CREATE INDEX IF NOT EXISTS ix_line_hashes ON line_hashes(hash);
CREATE INDEX IF NOT EXISTS ix_chunks_file ON chunks(file_id);
"""

MIN_GUARD_LINE = 40


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    return con


def line_hash(line: str) -> str | None:
    """Hash of a normalized line, or None if it is too short to be identifying."""
    norm = re.sub(r"\s+", " ", line.strip().lower())
    if len(norm) < MIN_GUARD_LINE:
        return None
    return hashlib.sha1(norm.encode()).hexdigest()[:20]


def delete_file(con: sqlite3.Connection, file_id: int):
    con.execute("DELETE FROM chunks_fts WHERE rowid IN (SELECT id FROM chunks WHERE file_id=?)", (file_id,))
    con.execute("DELETE FROM chunks WHERE file_id=?", (file_id,))
    con.execute("DELETE FROM line_hashes WHERE file_id=?", (file_id,))
    con.execute("DELETE FROM files WHERE id=?", (file_id,))
