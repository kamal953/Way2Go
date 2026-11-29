
from typing import Any
import re

from tools.web_search import WebSearchError, search_web


def _extract_price(text: str) -> float | None:
    """Extract a clearly stated INR price from search text."""

    if not text:
        return None

    patterns = [
        r"(?:₹|INR|Rs\.?)\s*([\d,]+(?:\.\d+)?)",
        r"([\d,]+(?:\.\d+)?)\s*(?:INR|rupees)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                continue

    return None


def research_hotels(
    destination: str,
    preference: str
) -> dict[str, Any]:

    query = (
        f"{preference} hotels in {destination} "
        "price per night INR rating booking"
    )

    try:
        results = search_web(query, max_results=6)

    except WebSearchError as exc:
        return {
            "options": [],
            "warnings": [str(exc)]
        }

    options = []
    seen = set()

    for result in results:
        title = (result.get("title") or "").strip()
        content = result.get("content") or ""
        url = result.get("url")

        if not title or title.lower() in seen:
            continue

        seen.add(title.lower())

        price = _extract_price(content)

        options.append({
            "name": title,
            "category": "hotel",
            "location": destination,
            "price": price,
            "price_unit": "per night",
            "currency": "INR",
            "price_status": (
                "published_unverified"
                if price is not None
                else "unknown"
            ),
            "rating": None,
            "availability_status": "unconfirmed",
            "source_url": url,
        })

    warnings = []

    if not options:
        warnings.append("No hotel sources were found.")
    else:
        warnings.append(
            "Hotel prices and availability must be confirmed on the source website."
        )

    return {
        "options": options,
        "warnings": warnings,
    }
