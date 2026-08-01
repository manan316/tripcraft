"""
Wikipedia REST API client for fetching place descriptions.

Uses the free, keyless Wikipedia REST API to get short summaries
for places that have a linked wikipedia/wikidata tag in OSM.

See: https://en.wikipedia.org/api/rest_v1/
"""

import httpx
import re

from app.core.config import settings
from app.core.rate_limiter import wikipedia_limiter
from app.core.redis import cache_get, cache_set, make_cache_key
from app.core.logging import get_logger

logger = get_logger("wikipedia_client")

MAX_DESCRIPTION_LENGTH = 200


def _parse_wikipedia_tag(tag: str) -> tuple[str, str]:
    """
    Parse an OSM wikipedia tag like 'en:Kyoto' or 'ja:京都市'
    into (language_code, article_title).
    """
    if ":" in tag:
        parts = tag.split(":", 1)
        return parts[0], parts[1]
    return "en", tag


async def get_summary(
    wikipedia_tag: str | None = None,
    wikidata_tag: str | None = None,
) -> str | None:
    """
    Fetch a short description for a place from Wikipedia.

    Tries wikipedia_tag first (direct article title), falls back to
    wikidata_tag (would require an extra lookup — simplified here to
    just try the English Wikipedia).

    Returns a truncated (~200 char) plain-text summary, or None.
    """
    if not wikipedia_tag and not wikidata_tag:
        return None

    # Determine article title and language
    if wikipedia_tag:
        lang, title = _parse_wikipedia_tag(wikipedia_tag)
    else:
        # For wikidata, we'd ideally resolve to an article title.
        # Simplified: skip wikidata-only places for now.
        return None

    # Normalize title for cache key
    title_normalized = title.strip().replace(" ", "_")
    cache_key = make_cache_key("wiki", lang, title_normalized)

    cached = await cache_get(cache_key)
    if cached is not None:
        logger.info("wiki_cache_hit", title=title)
        return cached

    try:
        await wikipedia_limiter.acquire()

        base_url = f"https://{lang}.wikipedia.org/api/rest_v1"
        url = f"{base_url}/page/summary/{title_normalized}"

        async with httpx.AsyncClient(
            headers={"User-Agent": settings.user_agent},
            timeout=10.0,
        ) as client:
            response = await client.get(url)

            if response.status_code == 404:
                logger.info("wiki_article_not_found", title=title, lang=lang)
                return None

            response.raise_for_status()

        data = response.json()
        extract = data.get("extract", "")

        if not extract:
            return None

        # Clean and truncate
        extract = re.sub(r"\s+", " ", extract).strip()
        if len(extract) > MAX_DESCRIPTION_LENGTH:
            # Truncate at word boundary
            truncated = extract[:MAX_DESCRIPTION_LENGTH]
            last_space = truncated.rfind(" ")
            if last_space > MAX_DESCRIPTION_LENGTH * 0.7:
                truncated = truncated[:last_space]
            extract = truncated + "..."

        await cache_set(cache_key, extract)
        logger.info("wiki_summary_fetched", title=title, length=len(extract))
        return extract

    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as e:
        logger.warning("wiki_fetch_failed", title=title, error=str(e))
        return None
