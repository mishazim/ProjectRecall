from recall.chunker import chunk_markdown
from recall.config import Config, Source
from recall.guard import staged_problems
from recall.indexer import build
from recall.search import SHORT_QUERY_VECTOR_WEIGHT, VECTOR_WEIGHT, fuse, search, vector_weight_for
from recall.store import connect

NOTE = """# Rover

## Bugs

### Encoder drift
The left wheel encoder drifted because the pull-up resistor was missing on channel B.

## Plans
Switch the planner from A* to D* Lite next month.
"""


def make_index(tmp_path, public=False):
    src = tmp_path / "rover"
    src.mkdir()
    (src / "notes.md").write_text(NOTE, encoding="utf-8")
    (src / ".env.md").write_text("API_KEY=abc", encoding="utf-8")
    cfg = Config(home=tmp_path / "home", sources=[Source("Rover", src, public=public)])
    con = connect(cfg.db_path)
    return cfg, con, build(cfg, con)


def test_chunks_carry_heading_breadcrumb():
    chunks = chunk_markdown(NOTE)
    assert [c.heading for c in chunks] == ["Rover > Bugs > Encoder drift", "Rover > Plans"]
    assert chunks[0].line == 6


def test_index_skips_secrets_and_is_incremental(tmp_path):
    cfg, con, stats = make_index(tmp_path)
    assert stats["indexed"] == 1
    assert build(cfg, con)["unchanged"] == 1


def test_bm25_search_finds_the_right_chunk(tmp_path):
    _, con, _ = make_index(tmp_path)
    hits = search(con, "why did the encoder drift?", mode="bm25")
    assert hits[0].heading.endswith("Encoder drift")
    assert search(con, "encoder", mode="bm25", source="Other") == []


def test_guard_blocks_private_lines_and_db_files(tmp_path):
    _, con, _ = make_index(tmp_path)
    diff = ("+++ b/README.md\n"
            "+The left wheel encoder drifted because the   pull-up resistor was missing on channel B.\n"
            "+An unrelated line that is long enough to be hashed by the guard.\n")
    problems = staged_problems(diff, ["README.md", "index.db"], con)
    assert len(problems) == 2


def test_guard_ignores_public_sources(tmp_path):
    _, con, _ = make_index(tmp_path, public=True)
    diff = "+++ b/README.md\n+Switch the planner from A* to D* Lite next month.\n"
    assert staged_problems(diff, ["README.md"], con) == []


def test_fusion_keeps_a_top_vector_hit_above_chunks_that_are_mediocre_in_both_lists():
    bm25, vector = [2, 3, 4], [1, 5, 6, 7, 2]
    scores = fuse([(1 - VECTOR_WEIGHT, bm25), (VECTOR_WEIGHT, vector)])
    assert max(scores, key=scores.get) == 1
    # Equal weights with the textbook k=60 rank chunk 2 first instead.
    unweighted = fuse([(0.5, bm25), (0.5, vector)], rrf_k=60)
    assert max(unweighted, key=unweighted.get) == 2


def test_fusion_promotes_a_keyword_match_that_vector_search_ranked_third():
    scores = fuse([(1 - VECTOR_WEIGHT, [9]), (VECTOR_WEIGHT, [1, 2, 9])])
    assert max(scores, key=scores.get) == 9


def test_short_queries_give_keyword_search_an_equal_say():
    assert vector_weight_for("WireGuard MTU") == SHORT_QUERY_VECTOR_WEIGHT
    # Stopwords do not count towards the length.
    assert vector_weight_for("what is the MTU for WireGuard?") == SHORT_QUERY_VECTOR_WEIGHT
    assert vector_weight_for("why did phones on the VPN fail on big downloads?") == VECTOR_WEIGHT
