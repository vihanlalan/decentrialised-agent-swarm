
import os
import re
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "corpus")

COMPANY_CORPUS_MAP = {
    "HackerRank": "hackerrank",
    "Claude": "claude",
    "Visa": "visa",
}


def _split_into_chunks(text: str, min_chars: int = 60) -> list[str]:
    """Split text on double-newlines (paragraphs). Filter tiny chunks."""
    raw = re.split(r"\n{2,}", text)
    chunks = []
    for chunk in raw:
        chunk = chunk.strip()
        if len(chunk) >= min_chars:
            chunks.append(chunk)
    return chunks


class CorpusRetriever:
    def __init__(self):
        self.chunks: list[str] = []          # all text chunks
        self.chunk_sources: list[str] = []   # company name per chunk
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.matrix = None
        self._load_corpus()

    def _load_corpus(self) -> None:
        """Load and chunk all corpus files."""
        if not os.path.isdir(CORPUS_DIR):
            raise FileNotFoundError(f"Corpus directory not found: {CORPUS_DIR}")

        for company, stem in COMPANY_CORPUS_MAP.items():
            path = os.path.join(CORPUS_DIR, f"{stem}.txt")
            if not os.path.exists(path):
                print(f"[retriever] WARNING: corpus file missing: {path}")
                continue
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            chunks = _split_into_chunks(text)
            self.chunks.extend(chunks)
            self.chunk_sources.extend([company] * len(chunks))

        if not self.chunks:
            raise RuntimeError("No corpus chunks loaded. Check corpus directory.")

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            stop_words="english",
            max_df=0.95,
            min_df=1,
        )
        self.matrix = self.vectorizer.fit_transform(self.chunks)

    def retrieve(
        self,
        query: str,
        company: Optional[str] = None,
        top_k: int = 4,
        score_threshold: float = 0.05,
    ) -> list[str]:
        """
        Return top-k relevant chunks for the query.
        If company is specified, filter to that company's corpus first;
        fall back to global search if no good match found.
        """
        if not query or not query.strip():
            return []

        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.matrix)[0]

        if company and company in COMPANY_CORPUS_MAP:
            company_mask = np.array(
                [1.0 if src == company else 0.0 for src in self.chunk_sources]
            )
            filtered_scores = scores * company_mask
            top_indices = np.argsort(filtered_scores)[::-1][:top_k]
            results = [
                (self.chunks[i], filtered_scores[i])
                for i in top_indices
                if filtered_scores[i] >= score_threshold
            ]
            if results:
                return [r[0] for r in results]

        top_indices = np.argsort(scores)[::-1][:top_k]
        results = [
            self.chunks[i]
            for i in top_indices
            if scores[i] >= score_threshold
        ]
        return results
