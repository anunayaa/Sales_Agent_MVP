"""
Simple keyword-based catalog search.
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

# Phrases that signal the customer is actually asking to browse/see options or get recommendations,
# as opposed to asking a detail question about something already discussed
# (e.g. "does it come with installation"). Checked against the raw lowercased
# message.
_SUGGESTION_PHRASES = (
    "recommend", "recommendation", "recommendations", "suggest", "suggestion", "suggestions",
    "show me", "show us", "what do you have", "what do you sell", "what products",
    "what all", "any options", "any other", "other options", "alternative",
    "alternatives", "compare", "comparison", "looking for", "in stock",
    "browse", "catalog", "which one", "which is best", "cheapest",
    "budget option", "something else", "do you have", "do you sell",
    "you have any", "you got", "you carry", "you offer",
    "need a", "need an", "want a", "want an", "list of", "range of",
    "what's available", "what is available", "available products",
    "price of", "cost of", "how much is", "how much does", "how much for",
    "any recommendations", "options do you", "products do you", "options",
    "buy", "purchase", "choose", "pick", "which should i", "which to buy",
    "which one is", "best", "top", "advise", "advice", "choices", "selection",
    "help me choose", "help me pick", "what should i buy", "what should i get",
    "tell me about", "what can i buy", "good option", "good options",
    "what do you recommend", "what would you recommend",
)


def has_suggestion_intent(text: str) -> bool:
    """True if the message reads like a request to browse/see product
    options or recommendations, rather than a follow-up detail question about something
    already discussed (e.g. "does it come with installation")."""
    lowered = text.lower()
    return any(phrase in lowered for phrase in _SUGGESTION_PHRASES)


def _tokenize(text: str) -> list[str]:
    return [w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS]


def _score_products(
    products: list,
    tokens: list[str],
    raw_text: str,
    max_price: float | None = None,
) -> list[tuple[float, "object"]]:
    scored: list[tuple[float, "object"]] = []
    for product in products:
        haystack = " ".join([
            product.name, product.category, product.description,
            product.specifications, product.faq,
        ])
        haystack_tokens = Counter(_tokenize(haystack))

        score = 0.0
        for token in tokens:
            if token in haystack_tokens:
                score += haystack_tokens[token]
            elif any(token in h or h in token for h in haystack_tokens):
                score += 0.5

        if max_price is not None and product.price > max_price:
            score *= OVER_BUDGET_PENALTY

        # Strong boost for a direct name match
        if product.name.lower() in raw_text.lower():
            score += NAME_MATCH_BONUS

        if score > 0:
            scored.append((score, product))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored


def search_products(
    query: str,
    top_k: int = 3,
    max_price: float | None = None,
    context_text: str | None = None,
) -> list[dict]:
    """Return the products most relevant to `query`.

    max_price: when given (typically the customer's known budget), products
    priced above it are deprioritized — see OVER_BUDGET_PENALTY — so budget
    fits rank first for open-ended questions, without hiding pricier items
    the customer asks about directly.

    context_text: recent conversation history or customer interest context
    to disambiguate short follow-ups like "which one do you recommend?".

    If the query has recommendation/suggestion intent or is a broad catalog
    inquiry that yields no direct keyword matches, representative catalog products
    (favoring the budget if provided) are returned.
    """
    products = get_all_products()
    if not products:
        return []

    query_tokens = _tokenize(query)
    scored = _score_products(products, query_tokens, query, max_price=max_price) if query_tokens else []

    # If no direct matches from the query alone, try scoring against conversation context
    if not scored and context_text:
        context_tokens = _tokenize(context_text)
        if context_tokens:
            scored = _score_products(products, context_tokens, context_text, max_price=max_price)

    # If still no keyword matches but the query asks for recommendations / browsing / options,
    # provide a diverse selection of catalog products (respecting budget if given)
    if not scored and (has_suggestion_intent(query) or not query_tokens):
        eligible = [p for p in products if (max_price is None or p.price <= max_price)] or products
        # Pick diverse products across categories if possible
        seen_cats = set()
        picked = []
        for p in eligible:
            if p.category not in seen_cats:
                seen_cats.add(p.category)
                picked.append((1.0, p))
                if len(picked) >= top_k:
                    break
        for p in eligible:
            if len(picked) >= top_k:
                break
            if (1.0, p) not in picked:
                picked.append((1.0, p))
        scored = picked

    if not scored:
        return []

    # Only keep hits within RELEVANCE_RATIO of the top score if there's a dominant match
    top_score = scored[0][0]
    if top_score >= NAME_MATCH_BONUS:
        RELEVANCE_RATIO = 0.5
        relevant = [pair for pair in scored if pair[0] >= top_score * RELEVANCE_RATIO]
    else:
        relevant = scored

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