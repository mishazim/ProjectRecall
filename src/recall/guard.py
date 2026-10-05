"""Pre-commit guard: refuse to commit index files or text from privately indexed notes."""
import sqlite3
import subprocess

from . import config
from .store import line_hash

BLOCKED_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".npy")


def staged_problems(diff: str, names: list[str], con: sqlite3.Connection | None) -> list[str]:
    problems = [f"{n}: index/database files must not be committed" for n in names
                if n.lower().endswith(BLOCKED_SUFFIXES)]
    if con is None:
        return problems
    current = "?"
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("+"):
            h = line_hash(line[1:])
            if h and con.execute("SELECT 1 FROM line_hashes WHERE hash=? LIMIT 1", (h,)).fetchone():
                problems.append(f"{current}: contains a line from a privately indexed note: {line[1:61].strip()}...")
    return problems


def main() -> int:
    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace").stdout

    names = git("diff", "--cached", "--name-only").splitlines()
    diff = git("diff", "--cached", "-U0", "--no-color")
    db = config.home() / "index.db"
    con = sqlite3.connect(db) if db.exists() else None
    if con is None:
        print("recall guard: no private index found; checking file types only")
    problems = staged_problems(diff, names, con)
    for p in problems:
        print("BLOCKED  " + p)
    return 1 if problems else 0
