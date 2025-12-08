#!/usr/bin/env python3
"""
semantic_indexer.py - Pluggable Semantic Index for ProjectMemory

Provides vector-based similarity search over events.
Default implementation uses TF-IDF (no external dependencies).
Can be swapped for FAISS, ChromaDB, etc.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set


@dataclass
class SemanticDocument:
    identifier: str
    text: str
    vector: Optional[List[float]] = None


class SemanticIndexer:
    """
    Lightweight TF-IDF based semantic indexer.

    Interface contract:
        - index_code(text: str, identifier: str) -> None
        - search(query: str, top_k: int = 5) -> List[str]
        - save() -> None
        - load() -> bool
    """

    def __init__(self, cache_dir: Path):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.cache_dir / "semantic_index.json"

        # Document store
        self.documents: Dict[str, SemanticDocument] = {}

        # IDF cache
        self._idf_cache: Dict[str, float] = {}
        self._total_docs = 0
        self._doc_freq: Counter = Counter()

        # Try to load existing index
        self.load()

    def index_code(self, text: str, identifier: str) -> None:
        """Index a text document with given identifier."""
        if not text or not identifier:
            return

        tokens = self._tokenize(text)
        if not tokens:
            return

        # Update document frequency
        unique_tokens = set(tokens)
        for token in unique_tokens:
            self._doc_freq[token] += 1

        self._total_docs += 1
        self._idf_cache.clear()  # Invalidate cache

        # Store document
        self.documents[identifier] = SemanticDocument(
            identifier=identifier,
            text=text,
            vector=None,  # Computed lazily
        )

    def search(self, query: str, top_k: int = 5) -> List[str]:
        """Search for similar documents, return identifiers."""
        if not query or not self.documents:
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        query_vector = self._compute_tfidf(query_tokens)

        # Score all documents
        scores: List[tuple] = []
        for doc_id, doc in self.documents.items():
            doc_tokens = self._tokenize(doc.text)
            doc_vector = self._compute_tfidf(doc_tokens)
            similarity = self._cosine_similarity(query_vector, doc_vector)
            if similarity > 0:
                scores.append((doc_id, similarity))

        # Sort by similarity descending
        scores.sort(key=lambda x: x[1], reverse=True)
        return [doc_id for doc_id, _ in scores[:top_k]]

    def save(self) -> None:
        """Persist index to disk."""
        try:
            data = {
                "version": 1,
                "total_docs": self._total_docs,
                "doc_freq": dict(self._doc_freq),
                "documents": {
                    doc_id: {"identifier": doc.identifier, "text": doc.text}
                    for doc_id, doc in self.documents.items()
                }
            }
            # Atomic write
            tmp_file = self.index_file.with_suffix(".tmp")
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            tmp_file.replace(self.index_file)
        except OSError:
            pass

    def load(self) -> bool:
        """Load index from disk. Returns True if successful."""
        if not self.index_file.exists():
            return False
        try:
            with open(self.index_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            self._total_docs = data.get("total_docs", 0)
            self._doc_freq = Counter(data.get("doc_freq", {}))

            for doc_id, doc_data in data.get("documents", {}).items():
                self.documents[doc_id] = SemanticDocument(
                    identifier=doc_data["identifier"],
                    text=doc_data["text"],
                )
            return True
        except (OSError, json.JSONDecodeError):
            return False

    def get_stats(self) -> Dict[str, int]:
        """Return index statistics."""
        return {
            "documents": len(self.documents),
            "vocabulary_size": len(self._doc_freq),
            "total_indexed": self._total_docs,
        }

    # --- Internal helpers ---

    def _tokenize(self, text: str) -> List[str]:
        """Word tokenization with underscore splitting for code identifiers."""
        import re
        # Extract identifiers (may contain underscores)
        raw_tokens = re.findall(r'\b[a-z_][a-z0-9_]*\b', text.lower())

        # Split underscore-joined tokens and collect all parts
        tokens = []
        for tok in raw_tokens:
            tokens.append(tok)  # Keep original (e.g., "calculate_risk")
            if '_' in tok:
                # Also add split parts (e.g., "calculate", "risk")
                parts = [p for p in tok.split('_') if p]
                tokens.extend(parts)

        # Filter stopwords
        stopwords = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'must', 'shall', 'can',
            'for', 'and', 'nor', 'but', 'or', 'yet', 'so', 'to', 'of',
            'in', 'on', 'at', 'by', 'with', 'from', 'as', 'into', 'this',
            'that', 'these', 'those', 'it', 'its', 'if', 'then', 'else',
            'not', 'no', 'none', 'only', 'own', 'same', 'than', 'too',
            'very', 'just', 'also', 'now', 'here', 'there', 'when', 'where',
            'def', 'class', 'return', 'import', 'self', 'none', 'true', 'false',
        }
        return [t for t in tokens if t not in stopwords and len(t) > 2]

    def _compute_tfidf(self, tokens: List[str]) -> Dict[str, float]:
        """Compute TF-IDF vector for a list of tokens."""
        tf = Counter(tokens)
        total = len(tokens)

        vector = {}
        for token, count in tf.items():
            tf_score = count / total
            idf_score = self._get_idf(token)
            vector[token] = tf_score * idf_score

        return vector

    def _get_idf(self, token: str) -> float:
        """Get inverse document frequency for a token."""
        if token in self._idf_cache:
            return self._idf_cache[token]

        doc_count = self._doc_freq.get(token, 0)
        if doc_count == 0:
            idf = 0.0
        else:
            idf = math.log(self._total_docs / doc_count) + 1

        self._idf_cache[token] = idf
        return idf

    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        """Compute cosine similarity between two sparse vectors."""
        if not vec1 or not vec2:
            return 0.0

        # Dot product
        dot = sum(vec1.get(k, 0) * vec2.get(k, 0) for k in set(vec1) | set(vec2))

        # Magnitudes
        mag1 = math.sqrt(sum(v * v for v in vec1.values()))
        mag2 = math.sqrt(sum(v * v for v in vec2.values()))

        if mag1 == 0 or mag2 == 0:
            return 0.0

        return dot / (mag1 * mag2)
