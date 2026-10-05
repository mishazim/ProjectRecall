# Retrieval

This page explains how a question becomes a ranked list of chunks, and why the ranking
settings have the values they do. The code is in `src/recall/search.py`.

## Step 1: keyword ranking

The question is lowercased and split into words. Common words such as "the", "how" and "why"
are dropped, because they match almost every chunk and say nothing about the topic.

The remaining words are joined with `OR` and sent to SQLite's FTS5 index. A chunk qualifies
if it contains **any** of the words, and FTS5 orders the qualifying chunks by BM25 score. The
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
- `w` is `VECTOR_WEIGHT`, the share of the score given to the vector list. It is **0.8**,
- `k` is `RRF_K`, which controls how fast the reward falls as position drops. It is **10**.

The chunks with the highest fused scores are returned.

### Why not equal weights and the usual k = 60

Plain RRF uses equal weights and `k = 60`, a value from the original research paper. On this
project's eval that setup ranked the right chunk first for 75.0% of the paraphrased
questions, while vector search alone managed 92.9%. Adding keyword search made results worse.

The cause shows up in a small example. Take a paraphrased question where:

- chunk **A** is the right answer. It is first in the vector list and shares no words with
  the question, so it is absent from the keyword list.
- chunk **B** is unrelated but shares one word with the question. It is first in the short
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
weight reflects that most questions put to a notes search are natural-language questions,
where the vector list is the more reliable of the two.

### Keyword matches still matter

The weighting does not switch keyword search off. With the current settings, a chunk that is
first in the keyword list beats a top vector hit that has no keyword match, as long as it is
also in the top four of the vector list:

| Chunk | Keyword position | Vector position | Score |
| --- | --- | --- | --- |
| Top vector hit, no keyword match | none | 1 | 0.8/11 = 0.0727 |
| Exact-term match | 1 | 4 | 0.2/11 + 0.8/14 = 0.0753 |

This is what rescues short exact-term queries such as `NUT` or `Plaid`, where the embedding
has little to work with and the right chunk sits a few places down the vector list.

## How the settings were chosen

`eval/sweep.py` runs the eval for every combination of vector weight and `k` and prints the
results split by question kind. This is hit@1 on the sample corpus:

| `k` | Vector weight | All (43) | Paraphrase (28) | Keyword (15) |
| --- | --- | --- | --- | --- |
| 60 | 0.5 (plain RRF) | 83.7% | 75.0% | 100.0% |
| 60 | 0.8 | 90.7% | 85.7% | 100.0% |
| 60 | 0.9 | 93.0% | 89.3% | 100.0% |
| 20 | 0.9 | 95.3% | 96.4% | 93.3% |
| **10** | **0.8** | **95.3%** | **96.4%** | **93.3%** |
| 10 | 0.9 | 95.3% | 96.4% | 93.3% |
| 5 | 0.8 | 95.3% | 96.4% | 93.3% |
| any | 1.0 (vector only) | 90.7% | 92.9% | 86.7% |
| any | 0.0 (keyword only) | 79.1% | 67.9% | 100.0% |

Several settings tie on hit@1. `k = 10` with weight 0.8 was picked because it also has the
best MRR@5 of the sweep (0.973), and its neighbours (weight 0.9, or `k = 5`) score the
same on hit@1, so the choice does not sit on a knife edge.

Treat the exact values with caution. They were tuned on the same 43 questions they are
reported on, over a corpus of 35 chunks, and the gap between the best hybrid setting and
vector-only search is two questions. The direction is well supported: weight the vector list
more heavily and use a small `k`. The second decimal place is not. See
[Evaluation](evaluation.md#limits-of-this-eval).

To try other values without editing code, `search()` accepts `vector_weight` and `rrf_k`
arguments. To change the defaults, edit the constants at the top of `search.py`, then re-run
the eval.

## Search modes

| Mode | What runs | When to use it |
| --- | --- | --- |
| `hybrid` | Both rankings, fused | The default, and what the MCP server uses |
| `bm25` | Keyword ranking only | Exact terms; also the fallback when Ollama is not running |
| `vector` | Vector ranking only | Comparing methods in the eval |

## Known limits

- **No stemming.** The keyword index treats "renew" and "renewing" as different words.
  SQLite's Porter stemmer was tried: it found more of the right chunks, but also more wrong
  ones, and the result on the current eval was a wash. It is worth another look once the eval
  is larger.
- **No reranker.** A reranking model that reads the question together with each candidate
  chunk would likely improve the ordering further, at the cost of speed and another local
  model.
- **Brute-force vector scan.** Every search loads all vectors from SQLite. That is fine for
  thousands of chunks and would need an approximate index for millions.
- **A fixed stopword list.** It is English-only and hand-written.
