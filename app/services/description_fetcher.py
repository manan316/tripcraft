"""
Description fetcher — gets Wikipedia summaries or generates template descriptions.
"""

import asyncio
from app.clients.wikipedia import get_summary
from app.core.logging import get_logger

logger = get_logger("description_fetcher")


async def fetch_description(place: dict, destination_name: str) -> str:
    """
    Get a description for a place:
    1. If it has a wikipedia tag, fetch from Wikipedia API
    2. Otherwise, generate a template description
    """
    # Try Wikipedia
    wiki_tag = place.get("wikipedia_tag")
    wikidata_tag = place.get("wikidata_tag")

    if wiki_tag or wikidata_tag:
        summary = await get_summary(wikipedia_tag=wiki_tag, wikidata_tag=wikidata_tag)
        if summary:
            # Store the Wikipedia title for reference
            if wiki_tag and ":" in wiki_tag:
                place["wikipedia_title"] = wiki_tag.split(":", 1)[1]
            return summary

    # Fallback: template description
    category = place.get("category", "place")
    name = place.get("name", "")

    # Clean destination name (remove country/region suffix for readability)
    dest_short = destination_name.split(",")[0].strip() if "," in destination_name else destination_name

    category_labels = {
        "Sightseeing": "A popular attraction",
        "Culture": "A cultural venue",
        "Nature": "A natural area",
        "Food & Cafes": "A dining spot",
        "Shopping": "A shopping destination",
        "Nightlife": "A nightlife venue",
    }

    label = category_labels.get(category, "A point of interest")
    return f"{label} in {dest_short}."


async def fetch_descriptions_batch(
    places: list[dict],
    destination_name: str,
    max_concurrent: int = 5,
) -> list[dict]:
    """
    Fetch descriptions for a batch of places, with concurrency limit.
    Modifies places in-place with 'description' and 'wikipedia_title' fields.
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def _fetch_one(place: dict) -> None:
        async with semaphore:
            place["description"] = await fetch_description(place, destination_name)

    await asyncio.gather(*[_fetch_one(p) for p in places])

    wiki_count = sum(1 for p in places if p.get("wikipedia_title"))
    logger.info(
        "descriptions_fetched",
        total=len(places),
        from_wikipedia=wiki_count,
        from_template=len(places) - wiki_count,
    )

    return places
