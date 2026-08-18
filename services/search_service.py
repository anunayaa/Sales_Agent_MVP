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

# Score bonus applied when the product's exact name appears in the query.
# Exposed so callers (e.g. the chat route's "don't re-show the same product"
# filter) can tell an explicit, deliberate product mention apart from an
# incidental keyword match.
NAME_MATCH_BONUS = 10

# Multiplier applied to a product's base (pre-name-bonus) score when it's
# priced above the customer's stated budget. This is a soft penalty, not a
# hard exclusion: it pushes over-budget items down the ranking for generic
# browsing queries, but an explicit name match still surfaces the product
# (the name bonus is added AFTER this penalty), so asking about a specific
# pricier item by name still works.
OVER_BUDGET_PENALTY = 0.3


def _tokenize(text: str) -> list[str]:
    return [w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS]


def search_products(query: str, top_k: int = 3, max_price: float | None = None) -> list[dict]:
    """Return the products most relevant to `query`.

    max_price: when given (typically the customer's known budget), products
    priced above it are deprioritized — see OVER_BUDGET_PENALTY — so budget
    fits rank first for open-ended questions, without hiding pricier items
    the customer asks about directly.

    Beyond just taking the top-k by score, this also drops any hit that
    isn't reasonably close to the best match (see RELEVANCE_RATIO below).
    Without this, a focused query like "tell me more about the AquaPure RO
    Mini" would still attach 2-3 barely-related products to the response —
    which visually reads as "here are more recommendations" even when the
    LLM's text doesn't say that. Collapsing to just the dominant match keeps
    the UI (product cards) honest about what's actually relevant.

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

        if max_price is not None and product.price > max_price:
            score *= OVER_BUDGET_PENALTY

        # Strong boost for a direct name match — customers often name the product.
        # Applied AFTER the budget penalty so an explicit mention still wins.
        if product.name.lower() in query.lower():
            score += NAME_MATCH_BONUS

        if score > 0:
            scored.append((score, product))

    if not scored:
        return []

    scored.sort(key=lambda pair: pair[0], reverse=True)

    # Only keep hits within RELEVANCE_RATIO of the top score. A query that
    # names one product (score dominated by the +10 name bonus) collapses to
    # that single product; a general/category query where scores are closer
    # together still returns several comparable matches.
    RELEVANCE_RATIO = 0.5
    top_score = scored[0][0]
    relevant = [pair for pair in scored if pair[0] >= top_score * RELEVANCE_RATIO]
    top = relevant[:top_k]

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