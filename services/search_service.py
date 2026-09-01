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
    # Generic connector/filler words that occasionally appear verbatim inside
    # unrelated product copy (e.g. "two-way audio" on a doorbell) and were
    # causing coincidental exact-word matches on totally unrelated products
    # for queries that don't actually name anything specific — these carry
    # no real product-relevance signal on their own.
    "two", "one", "also", "get", "some",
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

# Minimum length (for both sides) before the fuzzy "partial match" fallback
# below kicks in. Below this length, substring checks produce nonsense
# coincidental matches — e.g. the query word "products" contains "ro" as a
# substring, which used to spuriously match every product with "RO" in its
# name (AquaPure RO 7-Stage, AquaPure RO Mini), starving every other
# category out of a generic "what products do you have" query.
_MIN_FUZZY_LEN = 4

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


def _fuzzy_match(token: str, haystack_tokens) -> bool:
    """A conservative partial-match check: true only when one word is a
    genuine prefix of the other (catches plurals/word-forms like
    "purifier"/"purifiers", "camera"/"cameras"), and only once both words
    are long enough that a prefix match is meaningful. This replaces a plain
    "is this a substring anywhere" check, which matched short, coincidental
    fragments (e.g. "ro" inside "products") and let unrelated products
    outscore everything else on generic browsing queries."""
    if len(token) < _MIN_FUZZY_LEN:
        return False
    return any(
        len(h) >= _MIN_FUZZY_LEN and (token.startswith(h) or h.startswith(token))
        for h in haystack_tokens
    )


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
            elif _fuzzy_match(token, haystack_tokens):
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
    inquiry that yields no direct keyword matches, the FULL eligible catalog
    (favoring the budget if provided) is returned, uncapped — see the
    browse-fallback block below. `top_k` only limits *focused* keyword/name
    matches; it does not truncate a "what do you have" style listing.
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
    # list the FULL eligible catalog (favoring budget if provided) — no cap.
    # This is deliberately uncapped, unlike `top_k` (which stays tight for a
    # *focused* single-product question): when the customer is asking what's
    # available, they should see the whole range, however large the catalog
    # grows, not a truncated sample. Diverse-category ordering is kept (one
    # per category first) purely so the listing reads sensibly, not to cut
    # anything off.
    #
    # Also triggers when the only thing found so far is a weak, coincidental
    # fuzzy match (score < 1.0 — i.e. not even one full keyword hit) on a
    # suggestion-style query, e.g. "show me your full catalog" fuzzy-matching
    # "full" against an unrelated product's FAQ ("charge fully") shouldn't be
    # allowed to stand in for an actual catalog listing.
    has_weak_match_only = bool(scored) and scored[0][0] < 1.0
    effective_k = top_k
    if (not scored or has_weak_match_only) and (has_suggestion_intent(query) or not query_tokens):
        eligible = [p for p in products if (max_price is None or p.price <= max_price)] or products
        effective_k = max(top_k, len(eligible))  # uncapped: covers the whole eligible catalog
        # Order diverse-first (one per category, then the rest) purely for a
        # sensible reading order — every eligible product is still included.
        seen_cats = set()
        picked = []
        for p in eligible:
            if p.category not in seen_cats:
                seen_cats.add(p.category)
                picked.append((1.0, p))
        for p in eligible:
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

    top = relevant[:effective_k]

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