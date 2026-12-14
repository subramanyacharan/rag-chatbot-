"""Retrieve fund facts from the tagged chunk file. No embedding model."""
import json
import logging
import os

from src.phase2_knowledge_base.fund_registry import detect_fund_slug

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Kept so older relevance checks still accept a keyword hit.
RELEVANCE_MAX_DISTANCE = float(os.environ.get("RELEVANCE_MAX_DISTANCE", "1.15"))
KEYWORD_DISTANCE = 0.1


class FactRetriever:
    def __init__(
        self,
        db_dir=None,
        collection_name="mutual_fund_facts",
        chunks_file=None,
    ):
        self.db_dir = db_dir
        self.collection_name = collection_name
        self.chunks_file = chunks_file or os.environ.get(
            "CHUNKS_FILE", "data/chunks/all_tagged_chunks.json"
        )
        self._chunks = None
        self._loaded_mtime = None

    def _load(self) -> list:
        """Reload when the daily refresh replaces the chunks file."""
        mtime = os.path.getmtime(self.chunks_file)
        if self._chunks is None or mtime != self._loaded_mtime:
            with open(self.chunks_file, encoding="utf-8") as handle:
                self._chunks = json.load(handle)
            self._loaded_mtime = mtime
            logging.info("Loaded %d fact chunks from %s", len(self._chunks), self.chunks_file)
        return self._chunks

    def retrieve_context(self, query: str, top_k: int = 5, fund_slug: str | None = None):
        """Return fact sentences for the named fund. Matching is keyword-based."""
        fund_slug = fund_slug or detect_fund_slug(query)
        if not fund_slug:
            logging.info("No fund in query — skipping retrieval.")
            return []

        matches = [
            {
                "text": chunk["text"],
                "metadata": chunk["metadata"],
                "distance": KEYWORD_DISTANCE,
            }
            for chunk in self._load()
            if chunk.get("metadata", {}).get("fund_slug") == fund_slug
        ]
        logging.info("Found %d facts for %s", len(matches), fund_slug)
        return matches[:top_k]


def pick_source_chunk(query: str, chunks: list, context_fund: str | None = None) -> dict | None:
    """Citation chunk must belong to the fund named in the query."""
    if not chunks:
        return None
    fund_slug = detect_fund_slug(query) or (detect_fund_slug(context_fund) if context_fund else None)
    if not fund_slug:
        return None
    for chunk in chunks:
        if chunk["metadata"].get("fund_slug") == fund_slug:
            return chunk
    return None
