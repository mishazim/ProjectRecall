"""Sweep the two hybrid-fusion settings (vector weight and RRF k) on the sample corpus.

Prints hit@1 and MRR@5 for every combination, split by question kind, so a setting
can be chosen that holds up on paraphrased and exact-term questions alike.
"""
from run_eval import KINDS, load_golden, ranks_for, sample_index, score_by_kind

WEIGHTS = (0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
RRF_KS = (60, 20, 10, 5)


def main():
    golden = load_golden()
    with sample_index() as (con, _):
        for rrf_k in RRF_KS:
            print(f"\nrrf_k = {rrf_k}")
            print(f"{'vector_weight':>13}  " + "  ".join(f"{k + ' hit@1':>16} {'MRR@5':>6}" for k in KINDS))
            for w in WEIGHTS:
                by_kind = score_by_kind(golden, ranks_for(con, golden, "hybrid", vector_weight=w, rrf_k=rrf_k))
                print(f"{w:13.1f}  " + "  ".join(
                    f"{by_kind[k]['hit@1']:16.1%} {by_kind[k]['mrr@5']:6.3f}" for k in KINDS))


if __name__ == "__main__":
    main()
