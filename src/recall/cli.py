import argparse
import sys

from . import config, guard
from .embed import embed
from .indexer import build
from .search import search
from .store import connect


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="recall", description="Local RAG over your project notes")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create an empty config in the private data folder")
    sub.add_parser("index", help="index new and changed files")
    sub.add_parser("status", help="show what is indexed")
    sub.add_parser("guard", help="check staged git changes for private content")
    s = sub.add_parser("search", help="query the index")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--mode", choices=["hybrid", "bm25", "vector"], default="hybrid")
    s.add_argument("--project")
    args = ap.parse_args(argv)

    if args.cmd == "guard":
        return guard.main()
    if args.cmd == "init":
        home = config.home()
        home.mkdir(parents=True, exist_ok=True)
        cfg_file = home / "config.toml"
        if not cfg_file.exists():
            cfg_file.write_text(config.TEMPLATE, encoding="utf-8")
        print(f"Config: {cfg_file}")
        return 0

    cfg = config.load()
    con = connect(cfg.db_path)
    if args.cmd == "index":
        print(build(cfg, con, embed))
    elif args.cmd == "status":
        print(f"Index: {cfg.db_path}")
        for source, files, chunks in con.execute(
                "SELECT source, COUNT(DISTINCT file_id), COUNT(*) FROM chunks GROUP BY source ORDER BY source"):
            print(f"  {source:28} {files:4} files  {chunks:5} chunks")
    elif args.cmd == "search":
        for h in search(con, args.query, args.k, args.mode, args.project, embed):
            print(f"\n[{h.source}] {h.path}:{h.line}  {h.heading}\n{h.text[:500]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
