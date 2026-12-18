import math
import re
from collections import Counter
from typing import List, Tuple


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9-]+", text.lower())


class SimpleRAGRetriever:
    """Step 2b: Lightweight TF-cosine RAG retriever over product specification chunks."""

    def __init__(self) -> None:
        self._chunks: List[Tuple[str, str]] = []  # (doc_id, chunk_text)

    def add_document(self, doc_id: str, chunks: List[str]) -> None:
        for chunk in chunks:
            self._chunks.append((doc_id, chunk))

    def search(self, query: str, top_k: int = 3) -> List[dict]:
        q_tokens = Counter(_tokenize(query))
        if not q_tokens or not self._chunks:
            return []

        scored = []
        q_norm = math.sqrt(sum(v * v for v in q_tokens.values()))
        for doc_id, chunk in self._chunks:
            c_tokens = Counter(_tokenize(chunk))
            dot = sum(q_tokens[t] * c_tokens[t] for t in q_tokens)
            c_norm = math.sqrt(sum(v * v for v in c_tokens.values()))
            score = dot / (q_norm * c_norm) if (q_norm and c_norm) else 0.0
            if score > 0:
                scored.append({"doc_id": doc_id, "score": round(score, 4), "text": chunk})

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]
