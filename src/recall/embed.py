"""Embeddings from a local Ollama model. Nothing here leaves the machine."""
import json
import os
import urllib.request

import numpy as np

MODEL = os.environ.get("RECALL_EMBED_MODEL", "nomic-embed-text")
URL = os.environ.get("RECALL_OLLAMA_URL", "http://127.0.0.1:11434") + "/api/embed"
# nomic-embed-text is trained with task prefixes.
PREFIX = {"document": "search_document: ", "query": "search_query: "}


def embed(texts: list[str], kind: str = "document", batch: int = 32) -> np.ndarray:
    out = []
    for i in range(0, len(texts), batch):
        body = json.dumps({
            "model": MODEL,
            "input": [PREFIX[kind] + t for t in texts[i:i + batch]],
        }).encode()
        req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            out.extend(json.load(r)["embeddings"])
    vecs = np.asarray(out, dtype=np.float32)
    return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
