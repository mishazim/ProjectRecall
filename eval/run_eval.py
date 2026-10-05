"""Retrieval eval on the public sample corpus: BM25 vs. vector vs. hybrid.

A question counts as answered at rank r if the r-th retrieved chunk comes from the
expected file and contains the expected text. Questions are tagged `paraphrase`
(worded differently from the note) or `keyword` (an exact term from the note), and
belong to the `dev` split (used to tune settings) or the held-out `test` split.

    python eval/run_eval.py            score both splits and write results.json
    python eval/run_eval.py --check    only verify that every question has an answer chunk
"""
import json
import math
import shutil
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from recall import config
from recall.embed import embed
from recall.indexer import build
from recall.search import search
from recall.store import connect

ROOT = Path(__file__).resolve().parent.parent
K = 5
KINDS = ("all", "paraphrase", "keyword")
SPLITS = ("dev", "test")
MODES = ("bm25", "vector", "hybrid")


def load_golden(split: str | None = None) -> list[dict]:
    lines = (ROOT / "eval" / "golden.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(l) for l in lines if l.strip()]
    return [r for r in rows if split in (None, r["split"])]


@contextmanager
def sample_index():
    """Index sample_corpus/ into a throwaway folder and yield (connection, build stats)."""
    home = Path(tempfile.mkdtemp(prefix="recall-eval-"))
    try:
        cfg = config.load(ROOT / "sample_corpus")
        cfg.home = home
        con = connect(cfg.db_path)
        try:
            yield con, build(cfg, con, embed)
        finally:
            con.close()
    finally:
        shutil.rmtree(home, ignore_errors=True)


def is_answer(path: str, text: str, item: dict) -> bool:
    return Path(path).as_posix().endswith(item["file"]) and item["contains"].lower() in text.lower()


def unanswerable(con, golden) -> list[dict]:
    """Questions whose expected text is in no indexed chunk, e.g. because it spans a line break."""
    chunks = con.execute("SELECT path, text FROM chunks").fetchall()
    return [g for g in golden if not any(is_answer(p, t, g) for p, t in chunks)]


def first_hit_rank(hits, item) -> int | None:
    for rank, h in enumerate(hits, 1):
        if is_answer(h.path, h.text, item):
            return rank
    return None


def ranks_for(con, golden, mode, **search_args) -> list[int | None]:
    return [first_hit_rank(search(con, g["q"], K, mode, embed_fn=embed, **search_args), g) for g in golden]


def score(ranks: list[int | None]) -> dict:
    n = len(ranks)
    return {
        "n": n,
        "hit@1": sum(r == 1 for r in ranks) / n,
        "hit@3": sum(r is not None and r <= 3 for r in ranks) / n,
        "hit@5": sum(r is not None for r in ranks) / n,
        "mrr@5": sum(1 / r for r in ranks if r) / n,
    }


def score_by_kind(golden, ranks) -> dict:
    return {kind: score([r for g, r in zip(golden, ranks) if kind in ("all", g["kind"])]) for kind in KINDS}


def wilson(p: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion p observed on n questions."""
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def compare(ranks_a, ranks_b) -> tuple[int, int]:
    """Questions where a ranks the answer higher than b, and where it ranks it lower."""
    rr = lambda r: 1 / r if r else 0.0
    return (sum(rr(a) > rr(b) for a, b in zip(ranks_a, ranks_b)),
            sum(rr(a) < rr(b) for a, b in zip(ranks_a, ranks_b)))


def main():
    with sample_index() as (con, stats):
        golden = load_golden()
        missing = unanswerable(con, golden)
        if missing:
            sys.exit("No chunk contains the expected text for:\n" + "\n".join(f"  {g['q']}" for g in missing))
        print(f"Indexed {stats['indexed']} files, {stats['chunks']} chunks; {len(golden)} questions, all answerable")
        if "--check" in sys.argv:
            return

        results = {}
        for split in SPLITS:
            golden = load_golden(split)
            print(f"\n{split} split\n{'mode':8} {'questions':11} {'n':>3} {'hit@1':>6} {'hit@3':>6} {'hit@5':>6} {'MRR@5':>6}")
            ranks, results[split] = {}, {}
            for mode in MODES:
                t0 = time.perf_counter()
                ranks[mode] = ranks_for(con, golden, mode)
                ms = (time.perf_counter() - t0) / len(golden) * 1000
                by_kind = score_by_kind(golden, ranks[mode])
                for kind, row in by_kind.items():
                    label = f"{mode:8}" if kind == "all" else " " * 8
                    print(f"{label} {kind:11} {row['n']:3} {row['hit@1']:6.1%} {row['hit@3']:6.1%} "
                          f"{row['hit@5']:6.1%} {row['mrr@5']:6.3f}" + (f"   {ms:.1f} ms/query" if kind == "all" else ""))
                results[split][mode] = {**by_kind, "misses": [g["q"] for g, r in zip(golden, ranks[mode]) if r is None]}

            n, p = len(golden), results[split]["hybrid"]["all"]["hit@1"]
            lo, hi = wilson(p, n)
            print(f"hybrid hit@1 95% interval: {lo:.1%} to {hi:.1%}")
            results[split]["hybrid"]["hit@1_interval"] = [lo, hi]
            for other in ("vector", "bm25"):
                better, worse = compare(ranks["hybrid"], ranks[other])
                print(f"hybrid vs {other}: better on {better}, worse on {worse}, same on {n - better - worse}")
                results[split][f"hybrid_vs_{other}"] = {"better": better, "worse": worse, "same": n - better - worse}
    (ROOT / "eval" / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
