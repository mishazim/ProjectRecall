"""Heading-aware markdown chunking: each chunk carries its heading breadcrumb."""
import re
from dataclasses import dataclass

HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


@dataclass
class Chunk:
    heading: str
    line: int
    text: str


def chunk_markdown(text: str, max_chars: int = 1200) -> list[Chunk]:
    chunks: list[Chunk] = []
    stack: list[tuple[int, str]] = []
    buf: list[str] = []
    buf_line = 1
    in_code = False

    def crumb() -> str:
        return " > ".join(t for _, t in stack)

    def flush(next_line: int):
        nonlocal buf, buf_line
        body = "\n".join(buf).strip()
        if body:
            chunks.append(Chunk(crumb(), buf_line, body))
        buf, buf_line = [], next_line

    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING.match(line)
        if m:
            flush(i)
            level = len(m[1])
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, m[2]))
            continue
        size = sum(len(b) + 1 for b in buf)
        # Prefer to split on a blank line; force a split if a block runs far over.
        if (not line.strip() and size >= max_chars and not in_code) or size >= 2 * max_chars:
            flush(i)
        if not buf:
            buf_line = i
        buf.append(line)
    flush(0)
    return chunks
