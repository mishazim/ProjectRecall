"""Sweep the hybrid-fusion settings on the dev questions.

Part 1 applies one vector weight to every query, for each RRF k. Part 2 keeps the
default weight for long queries and sweeps the short-query rule: how many content
words count as "short", and which weight short queries get. Both print hit@1 and
MRR@5 split by question kind. The test split is never touched here: it stays unseen
until the settings are fixed.
"""
from recall.embed import embed
from recall.search import VECTOR_WEIGHT, content_words, search

from run_eval import K, KINDS, first_hit_rank, load_golden, ranks_for, sample_index, score_by_kind

WEIGHTS = (0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
RRF_KS = (60, 20, 10, 5)
SHORT_WORDS = (0, 2, 3, 4)
SHORT_WEIGHTS = (0.3, 0.5, 0.6)
HEADER = "  ".join(f"{k + ' hit@1':>16} {'MRR@5':>6}" for k in KINDS)


def row(by_kind) -> str:
    return "  ".join(f"{by_kind[k]['hit@1']:16.1%} {by_kind[k]['mrr@5']:6.3f}" for k in KINDS)


def main():
    golden = load_golden("dev")
    with sample_index() as (con, stats):
        print(f"{stats['chunks']} chunks, {len(golden)} dev questions")
        for rrf_k in RRF_KS:
            print(f"\nrrf_k = {rrf_k}")
            print(f"{'vector_weight':>13}  {HEADER}")
            for w in WEIGHTS:
                ranks = ranks_for(con, golden, "hybrid", vector_weight=w, rrf_k=rrf_k)
                print(f"{w:13.1f}  {row(score_by_kind(golden, ranks))}")

        print(f"\nshort-query rule (long queries use {VECTOR_WEIGHT}, default rrf_k)")
        print(f"{'max words':>9} {'weight':>6}  {HEADER}")
        for max_words in SHORT_WORDS:
            for short_weight in SHORT_WEIGHTS if max_words else (VECTOR_WEIGHT,):
                ranks = []
                for g in golden:
                    w = short_weight if len(content_words(g["q"])) <= max_words else VECTOR_WEIGHT
                    ranks.append(first_hit_rank(search(con, g["q"], K, "hybrid", embed_fn=embed, vector_weight=w), g))
                print(f"{max_words:9} {short_weight:6.1f}  {row(score_by_kind(golden, ranks))}")


if __name__ == "__main__":
    main()
