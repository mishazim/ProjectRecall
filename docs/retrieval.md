# Retrieval

This page explains how a question becomes a ranked list of chunks, and why the ranking
settings have the values they do. The code is in `src/recall/search.py`.

## Step 1: keyword ranking

The question is lowercased and split into words. Common words such as "the", "how" and "why"
are dropped, because they match almost every chunk and say nothing about the topic. What is
left are the question's **content words**.

The content words are joined with `OR` and sent to SQLite's FTS5 index. A chunk qualifies if
it contains **any** of the words, and FTS5 orders the qualifying chunks by BM25 score. The
top 30 are kept.

A chunk that contains none of the words is not in this list at all. That is common for
paraphrased questions, and it matters in step 3.

## Step 2: vector ranking

The question is embedded with the same local model that embedded the chunks. Its vector is
compared with every chunk's vector by dot product, which equals cosine similarity because all
vectors have length 1. The 30 most similar chunks are kept.

Unlike the keyword list, this list is never empty. Every chunk has some similarity to every
question, so the list always has 30 entries (or every chunk, if the index is smaller).

## Step 3: fusion

The two lists are merged with weighted reciprocal rank fusion. A chunk's fused score is:

```
score = (1 - w) / (k + keyword position)  +  w / (k + vector position)
```

- *position* is 1 for the top chunk of a list, 2 for the next, and so on,
- a chunk that is missing from a list gets nothing from that list,
- `k` is `RRF_K`, which controls how fast the reward falls as position drops. It is **10**,
- `w` is the share of the score given to the vector list. It depends on the question:

| Question | `w` | Constant |
| --- | --- | --- |
| More than 3 content words | **0.8** | `VECTOR_WEIGHT` |
| 3 content words or fewer | **0.5** | `SHORT_QUERY_VECTOR_WEIGHT` |

The chunks with the highest fused scores are returned.

### Why not equal weights and the usual k = 60

Plain RRF uses equal weights and `k = 60`, a value from the original research paper. On this
project's paraphrased dev questions that setup ranks the right chunk first 63.5% of the time,
while vector search alone manages 77.8%. Adding keyword search makes results worse.

The cause shows up in a small example. Take a paraphrased question where:

- chunk **A** is the right answer. It is first in the vector list and shares no words with
  the question, so it is absent from the keyword list.
- chunk **B** is unrelated but shares one word with the question. It is first in the
  keyword list and 30th in the vector list.

| Settings | A's score | B's score | Winner |
| --- | --- | --- | --- |
| `w = 0.5`, `k = 60` | 0.5/61 = 0.0082 | 0.5/61 + 0.5/90 = 0.0138 | B (wrong) |
| `w = 0.8`, `k = 10` | 0.8/11 = 0.0727 | 0.2/11 + 0.8/40 = 0.0382 | A (right) |

Two things go wrong in the first row:

1. **`k = 60` flattens the lists.** Position 1 earns 1/61 and position 30 earns 1/90, only a
   third less. Being the best match barely beats being the 30th. So simply appearing in both
   lists outweighs being first in one.
2. **The lists are not equally trustworthy.** The vector list always has 30 entries, so every
   keyword match, however weak, also collects points from the vector list. With equal weights
   a single shared word is enough to overtake the best semantic match.

A smaller `k` makes the top positions count for much more than the tail. A higher vector
weight reflects that for a natural-language question the vector list is the more reliable of
the two.

### Why short questions get a different weight

A short query such as `WireGuard MTU` or `PGN` is usually a lookup of an exact term. Keyword
search is at its best there: on the dev questions it ranks the right chunk first for every
exact-term query. Vector search is at its worst, because one or two words give the embedding
model little meaning to work with (77.8% on the same queries).

With `w = 0.8` for every question, the hybrid inherits that weakness and gets only 83.3% of
exact-term queries right. So queries of three content words or fewer use `w = 0.5`. At equal
weights with `k = 10`, the top keyword match beats a top vector hit that has no keyword match
as long as it appears anywhere in the vector list:

| Chunk | Keyword position | Vector position | Score at `w = 0.5` |
| --- | --- | --- | --- |
| Top vector hit, no keyword match | none | 1 | 0.5/11 = 0.0455 |
| Exact-term match | 1 | 30 | 0.5/11 + 0.5/40 = 0.0580 |

Longer questions keep `w = 0.8`. Even there keyword search still has a say: a chunk that is
first in the keyword list overtakes such a top vector hit when it is also in the top four of
the vector list (0.2/11 + 0.8/14 = 0.0753, against 0.0727).

Query length is a blunt signal. A short question can be a paraphrase ("certs not renewing"),
and a long one can hinge on one exact term. The rule is kept because it is simple, costs
nothing at query time, and helps on the dev questions without hurting any paraphrased one.

## How the settings were chosen

The questions in `eval/golden.jsonl` are divided into a **dev** split, used for tuning, and a
held-out **test** split, used only to report the final numbers. `eval/sweep.py` runs every
combination of settings on the 99 dev questions. [Evaluation](evaluation.md) describes the
splits.

First, one weight for all questions. This is hit@1 on dev:

| `k` | Vector weight | All (99) | Paraphrase (63) | Keyword (36) |
| --- | --- | --- | --- | --- |
| 60 | 0.5 (plain RRF) | 75.8% | 63.5% | 97.2% |
| 60 | 0.8 | 80.8% | 76.2% | 88.9% |
| 20 | 0.7 | 81.8% | 77.8% | 88.9% |
| **10** | **0.8** | **81.8%** | **81.0%** | **83.3%** |
| 10 | 0.9 | 79.8% | 79.4% | 80.6% |
| 5 | 0.7 | 81.8% | 81.0% | 83.3% |
| any | 1.0 (vector only) | 77.8% | 77.8% | 77.8% |

Several settings tie at 81.8%, and their MRR@5 values are within 0.004 of each other, which
is less than one question's worth. `k = 10` with weight 0.8 is among the tied leaders and has
the joint-best paraphrase score, so it stays.

The table also shows the trade-off a single weight cannot escape: every step toward the
vector list helps paraphrases and hurts exact-term queries. The short-query rule addresses
that. With long questions fixed at 0.8 and `k = 10`:

| Short means at most | Short-query weight | All (99) | Paraphrase (63) | Keyword (36) |
| --- | --- | --- | --- | --- |
| no rule | | 81.8% | 81.0% | 83.3% |
| 2 words | 0.5 | 85.9% | 81.0% | 94.4% |
| **3 words** | **0.5** | **86.9%** | **81.0%** | **97.2%** |
| 3 words | 0.3 | 86.9% | 81.0% | 97.2% |
| 3 words | 0.6 | 84.8% | 81.0% | 91.7% |
| 4 words | 0.5 | 84.8% | 77.8% | 97.2% |

Three words with weight 0.5 ties for the best result. Weight 0.3 scores the same; 0.5 was
chosen as the smaller departure from the default. Stretching the rule to four words starts
to catch real paraphrased questions and costs accuracy there.

Two cautions:

- These tables are dev numbers. Settings chosen on a set of questions look better on that set
  than they really are. The honest figures are the test-split results in
  [Evaluation](evaluation.md#current-results).
- The eval's exact-term queries are all short and its paraphrased questions mostly long,
  because that is how they were written. The length rule fits that pattern neatly. Real
  queries will be more mixed, so expect a smaller gain in practice.

To try other values without editing code, `search()` accepts `vector_weight` and `rrf_k`
arguments; passing `vector_weight` turns the length rule off for that call. To change the
defaults, edit the constants at the top of `search.py`, re-run the sweep, then re-run the
eval.

## Search modes

| Mode | What runs | When to use it |
| --- | --- | --- |
| `hybrid` | Both rankings, fused | The default, and what the MCP server uses |
| `bm25` | Keyword ranking only | Exact terms; also the fallback when Ollama is not running |
| `vector` | Vector ranking only | Comparing methods in the eval |

## Known limits

- **No stemming.** The keyword index treats "renew" and "renewing" as different words.
  SQLite's Porter stemmer was tried on the dev questions. It improved keyword search on its
  own (hit@1 from 67.7% to 70.7%) but the hybrid result was one question worse, so it was
  left out.
- **No reranker.** A reranking model that reads the question together with each candidate
  chunk would likely improve the ordering further, at the cost of speed and another local
  model. Paraphrased questions are where the remaining errors are.
- **Query length is a crude stand-in for query type.** See above.
- **Brute-force vector scan.** Every search loads all vectors from SQLite. That is fine for
  thousands of chunks and would need an approximate index for millions.
- **A fixed stopword list.** It is English-only and hand-written.
