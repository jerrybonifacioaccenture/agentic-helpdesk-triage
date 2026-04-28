import json
import logging
import math
from pathlib import Path
from typing import Literal, Optional

from src.agent.models import KBArticle, ToolError

logger = logging.getLogger(__name__)


def _load_kb_articles() -> list[KBArticle]:
    """Load KB articles from JSON file."""
    kb_path = Path(__file__).parent.parent.parent / "data" / "kb_articles.json"
    with open(kb_path) as f:
        data = json.load(f)
    return [KBArticle(**article) for article in data["articles"]]


def _tf_idf_score(query: str, text: str) -> float:
    """Simple TF-IDF-like scoring: count query terms in text, normalized by text length."""
    query_terms = set(query.lower().split())
    text_lower = text.lower()

    matches = sum(1 for term in query_terms if term in text_lower)
    if matches == 0:
        return 0.0

    # Penalize very short matches, favor longer text
    text_word_count = len(text_lower.split())
    return min(1.0, matches / max(1, len(query_terms)) * (1 + math.log(1 + text_word_count)))


def lookup_kb(
    query: str,
    category: Optional[Literal["network", "security", "access", "hardware", "general"]] = None,
) -> list[KBArticle] | ToolError:
    """
    Searches the IT knowledge base for articles matching a query.

    Use this BEFORE making a routing decision when the ticket subject suggests a known issue
    (password, VPN, network outage, printer, access). DO NOT use this for: ambiguous tickets
    where you can't form a query, VIP user requests (always escalate), or tickets mentioning
    legal/compliance (escalate to security). Input: 'query' is the search term (e.g. 'password
    reset windows'), 'category' optional filter. Returns articles ranked by relevance, max 5.
    Returns ToolError NOT_FOUND if no match (try a broader query). Returns AMBIGUOUS_QUERY if
    query is too short (<3 chars).

    Args:
        query: Search string (e.g., "password reset", "network outage")
        category: Optional category filter

    Returns:
        List of matching KBArticle objects (max 5), ranked by relevance, or ToolError
    """
    if not query or len(query.strip()) < 3:
        logger.error("lookup_kb: query too short", extra={"query_len": len(query.strip())})
        return ToolError(
            reason_code="AMBIGUOUS_QUERY",
            guidance="Query must be at least 3 characters. Please rephrase your search.",
            retry_recommended=True,
        )

    try:
        articles = _load_kb_articles()

        # Filter by category if provided
        if category:
            articles = [a for a in articles if a.category == category]

        # Score articles
        scored: list[tuple[KBArticle, float]] = []
        for article in articles:
            # Search in title, content, and tags
            title_score = _tf_idf_score(query, article.title)
            content_score = _tf_idf_score(query, article.content)
            tags_score = 1.0 if any(query.lower() in tag.lower() for tag in article.tags) else 0.0

            # Weighted average: title is most important
            overall_score = title_score * 0.5 + content_score * 0.3 + tags_score * 0.2
            if overall_score > 0:
                scored.append((article, overall_score))

        if not scored:
            logger.warning("lookup_kb: no articles found", extra={"query": query, "category": category})
            return ToolError(
                reason_code="NOT_FOUND",
                guidance=f"No articles found for '{query}'. Try a broader search term or check the category.",
                retry_recommended=True,
            )

        # Sort by score descending, limit to 5
        scored.sort(key=lambda x: x[1], reverse=True)
        results = [article for article, _ in scored[:5]]

        logger.info(
            "lookup_kb: success",
            extra={"query": query, "category": category, "results_count": len(results)},
        )
        return results

    except Exception as e:
        logger.exception("lookup_kb: system error", extra={"query": query, "error": str(e)})
        return ToolError(
            reason_code="SYSTEM_ERROR",
            guidance=f"KB lookup failed: {str(e)}",
            retry_recommended=True,
        )
