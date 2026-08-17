"""
Simple keyword-based catalog search.

For an MVP-sized catalog (dozens to a few hundred products), a vector database
is unnecessary overhead — it adds two heavy dependencies (chromadb,
sentence-transformers), a persistent index to keep in sync, and a slower cold
start, for a retrieval quality gain that only starts to matter at much larger
catalog sizes. This module scores products by simple token overlap against
name/category/description/specifications/faq, which is fast, dependency-free,
and easy to debug.

If the catalog grows into the hundreds/thousands of products, swap this
module out for a real vector store — the RAG pipeline (services/rag_service.py)
only depends on `search_products(query, top_k)` returning the same shape, so
the rest of the app does not need to change.
"""
from __future__ import annotations

import re
from collections import Counter

from services.product_service import get_all_products

_WORD_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {
    "the", "a", "an", "is", "are", "do", "does", "for", "of", "to", "in", "on",
    "and", "or", "with", "what", "how", "i", "me", "my", "you", "your", "it",
    "this", "that", "can", "will", "need", "want", "have", "has", "please",
}


def _tokenize(text: str) -> list[str]:
    return [w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS]


def search_products(query: str, top_k: int = 3) -> list[dict]:
    """Return the top-k products most relevant to `query`.

    Returns the same shape the RAG pipeline expects:
    [{"text": <flattened product text>, "metadata": {...}, "score": float}, ...]
    """
    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    products = get_all_products()
    scored: list[tuple[float, "object"]] = []

    for product in products:
        haystack = " ".join([
            product.name, product.category, product.description,
            product.specifications, product.faq,
        ])
        haystack_tokens = Counter(_tokenize(haystack))

        score = 0.0
        for token in query_tokens:
            if token in haystack_tokens:
                score += haystack_tokens[token]
            # Reward partial/substring matches too (e.g. "purifier" vs "purifiers")
            elif any(token in h or h in token for h in haystack_tokens):
                score += 0.5

        # Strong boost for a direct name match — customers often name the product.
        if product.name.lower() in query.lower():
            score += 10

        if score > 0:
            scored.append((score, product))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top = scored[:top_k]

    return [
        {
            "text": product.as_document_text(),
            "metadata": {
                "product_id": product.id, "name": product.name,
                "category": product.category, "price": product.price,
            },
            "score": score,
        }
        for score, product in top
    ]
