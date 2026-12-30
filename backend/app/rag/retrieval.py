"""
Hybrid retrieval engine: BM25 lexical scoring + dense/lexical semantic vectors
fused via Reciprocal Rank Fusion (RRF), with balanced multi-document allocation
and zero pickle deserialization.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from app.core.logging import logger

WORD_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "is", "was", "are", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could", "should",
    "may", "might", "can", "this", "that", "these", "those", "it", "its", "their",
    "they", "we", "our", "you", "your", "what", "which", "who", "whom", "where",
    "when", "why", "how", "about", "into", "through", "over", "under", "between",
}


def tokenize(text: str, drop_stopwords: bool = True) -> List[str]:
    tokens = WORD_RE.findall(text.lower())
    if drop_stopwords:
        filtered = [t for t in tokens if len(t) > 1 and t not in STOPWORDS]
        return filtered or tokens
    return tokens


@dataclass(frozen=True)
class IndexedChunk:
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str
    token_estimate: int


@dataclass(frozen=True)
class ScoredChunk:
    chunk: IndexedChunk
    rrf_score: float
    bm25_score: float
    semantic_score: float
    citation_id: str = ""


class _OptionalEmbedder:
    """
    Lazy loader for sentence-transformers embeddings.
    Falls back cleanly to TF-IDF cosine similarity when unavailable or disabled
    via EMBEDDING_BACKEND=tfidf (ideal for fast tests & low-memory containers).
    """

    def __init__(self, model_name: str, backend: str = "auto"):
        self.model_name = model_name
        self.backend = backend.lower()
        self._model = None
        self._attempted = False

    @property
    def active_backend(self) -> str:
        if self._model is not None:
            return f"sentence-transformers:{self.model_name}"
        return "tfidf-cosine"

    def ensure_loaded(self):
        if self._attempted or self.backend in {"tfidf", "lexical", "none"}:
            return self._model
        self._attempted = True
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            logger.info("Loaded dense embedding model: %s", self.model_name)
        except Exception as exc:
            logger.info("Using lightweight TF-IDF cosine semantic fallback (%s)", type(exc).__name__)
            self._model = None
        return self._model

    def encode(self, texts: Sequence[str]):
        model = self.ensure_loaded()
        if model is None:
            return None
        return model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)


class HybridRetriever:
    def __init__(self, embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2", embedding_backend: str = "auto"):
        self._embedder = _OptionalEmbedder(embedding_model, embedding_backend)
        self._embedding_cache: Dict[str, List[float]] = {}

    @property
    def semantic_backend(self) -> str:
        return self._embedder.active_backend

    def _bm25_scores(self, query_tokens: List[str], docs_tokens: List[List[str]], k1: float = 1.5, b: float = 0.75) -> List[float]:
        n = len(docs_tokens)
        if n == 0 or not query_tokens:
            return [0.0] * n
        df: Counter[str] = Counter()
        doc_lens = []
        tfs = []
        for toks in docs_tokens:
            doc_lens.append(len(toks))
            tf = Counter(toks)
            tfs.append(tf)
            for term in tf.keys():
                df[term] += 1
        avgdl = sum(doc_lens) / max(1, n)
        scores = [0.0] * n
        for i in range(n):
            dl = doc_lens[i] or 1
            tf = tfs[i]
            s = 0.0
            for q in query_tokens:
                freq = tf.get(q, 0)
                if freq == 0:
                    continue
                doc_freq = df.get(q, 0)
                idf = math.log(1.0 + (n - doc_freq + 0.5) / (doc_freq + 0.5))
                denom = freq + k1 * (1.0 - b + b * dl / avgdl)
                s += idf * (freq * (k1 + 1.0)) / denom
            scores[i] = s
        return scores

    def _tfidf_cosine_scores(self, query_tokens: List[str], docs_tokens: List[List[str]]) -> List[float]:
        n = len(docs_tokens)
        if n == 0 or not query_tokens:
            return [0.0] * n
        df: Counter[str] = Counter()
        for toks in docs_tokens:
            for term in set(toks):
                df[term] += 1
        idf = {t: math.log((1.0 + n) / (1.0 + c)) + 1.0 for t, c in df.items()}

        q_tf = Counter(query_tokens)
        q_vec = {t: (1.0 + math.log(c)) * idf.get(t, 1.0) for t, c in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scores = [0.0] * n
        for i, toks in enumerate(docs_tokens):
            if not toks:
                continue
            d_tf = Counter(toks)
            dot = 0.0
            d_norm_sq = 0.0
            for t, c in d_tf.items():
                w = (1.0 + math.log(c)) * idf.get(t, 1.0)
                d_norm_sq += w * w
                if t in q_vec:
                    dot += w * q_vec[t]
            scores[i] = dot / (q_norm * (math.sqrt(d_norm_sq) or 1.0))
        return scores

    def _dense_scores(self, query: str, chunks: List[IndexedChunk]) -> Optional[List[float]]:
        if self._embedder.backend in {"tfidf", "lexical", "none"}:
            return None
        missing = [c for c in chunks if c.chunk_id not in self._embedding_cache]
        if missing:
            encoded = self._embedder.encode([c.text for c in missing])
            if encoded is None:
                return None
            for c, vec in zip(missing, encoded):
                self._embedding_cache[c.chunk_id] = [float(x) for x in vec]
        q_encoded = self._embedder.encode([query])
        if q_encoded is None:
            return None
        q_vec = [float(x) for x in q_encoded[0]]
        scores = []
        for c in chunks:
            d_vec = self._embedding_cache.get(c.chunk_id)
            if not d_vec:
                scores.append(0.0)
                continue
            scores.append(sum(a * b for a, b in zip(q_vec, d_vec)))
        return scores

    def _rank_list(self, scores: List[float]) -> Dict[int, int]:
        ordered = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return {idx: rank + 1 for rank, idx in enumerate(ordered)}

    def search(
        self,
        chunks: List[IndexedChunk],
        query: str,
        top_k: int = 8,
        document_ids: Optional[Iterable[str]] = None,
        balanced: bool = True,
        rrf_k: int = 60,
    ) -> List[ScoredChunk]:
        if not chunks:
            return []

        if document_ids is not None:
            allowed = set(document_ids)
            pool = [c for c in chunks if c.document_id in allowed]
        else:
            pool = list(chunks)
        if not pool:
            return []

        query_tokens = tokenize(query)
        docs_tokens = [tokenize(c.text) for c in pool]

        bm25_scores = self._bm25_scores(query_tokens, docs_tokens)
        dense_scores = self._dense_scores(query, pool)
        sem_scores = dense_scores if dense_scores is not None else self._tfidf_cosine_scores(query_tokens, docs_tokens)

        bm25_ranks = self._rank_list(bm25_scores)
        sem_ranks = self._rank_list(sem_scores)

        scored: List[ScoredChunk] = []
        for i, chunk in enumerate(pool):
            rrf = (1.0 / (rrf_k + bm25_ranks[i])) + (1.0 / (rrf_k + sem_ranks[i]))
            # Light boost when exact query phrase appears verbatim
            if query.strip() and len(query.strip()) > 3 and query.strip().lower() in chunk.text.lower():
                rrf += 0.008
            scored.append(
                ScoredChunk(
                    chunk=chunk,
                    rrf_score=round(rrf, 6),
                    bm25_score=round(bm25_scores[i], 4),
                    semantic_score=round(sem_scores[i], 4),
                )
            )

        scored.sort(key=lambda s: s.rrf_score, reverse=True)

        # Deduplicate near-identical chunk prefixes
        deduped: List[ScoredChunk] = []
        seen_prefixes = set()
        for item in scored:
            prefix = " ".join(item.chunk.text.lower().split()[:18])
            if prefix in seen_prefixes:
                continue
            seen_prefixes.add(prefix)
            deduped.append(item)

        if balanced and len({s.chunk.document_id for s in deduped}) > 1:
            selected = self._balanced_select(deduped, top_k=top_k)
        else:
            selected = deduped[:top_k]

        # Assign stable citation IDs [C1], [C2], ...
        return [
            ScoredChunk(
                chunk=s.chunk,
                rrf_score=s.rrf_score,
                bm25_score=s.bm25_score,
                semantic_score=s.semantic_score,
                citation_id=f"C{idx}",
            )
            for idx, s in enumerate(selected, start=1)
        ]

    def _balanced_select(self, scored: List[ScoredChunk], top_k: int) -> List[ScoredChunk]:
        by_doc: Dict[str, List[ScoredChunk]] = defaultdict(list)
        for item in scored:
            by_doc[item.chunk.document_id].append(item)

        doc_ids = list(by_doc.keys())
        per_doc_min = max(1, top_k // len(doc_ids))
        chosen: List[ScoredChunk] = []
        chosen_ids = set()

        for doc_id in doc_ids:
            for item in by_doc[doc_id][:per_doc_min]:
                if len(chosen) < top_k and item.chunk.chunk_id not in chosen_ids:
                    chosen.append(item)
                    chosen_ids.add(item.chunk.chunk_id)

        if len(chosen) < top_k:
            for item in scored:
                if len(chosen) >= top_k:
                    break
                if item.chunk.chunk_id not in chosen_ids:
                    chosen.append(item)
                    chosen_ids.add(item.chunk.chunk_id)

        chosen.sort(key=lambda s: s.rrf_score, reverse=True)
        return chosen
