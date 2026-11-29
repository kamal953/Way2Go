
from typing import Any

import httpx

from tools.web_search import WebSearchError, search_web


def _numeric_fee(value: Any) -> float | None:
    """Only accept an actual numeric entry fee."""

    if value is None:
        return None

    try:
        fee = float(str(value).replace(",", "").replace("₹", "").strip())
        return fee if fee >= 0 else None
    except (TypeError, ValueError):
        return None


def research_attractions(
    destination: str,
    interests: list[str]
) -> dict[str, Any]:

    warnings: list[str] = []
    attractions: list[dict[str, Any]] = []
    seen: set[str] = set()

    # 1. Find attractions using OpenStreetMap.
    try:
        geocode_response = httpx.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": destination,
                "format": "jsonv2",
                "limit": 1,
            },
            headers={
                "User-Agent": "AI-Travel-Planner-Academic-Demo/0.1"
            },
            timeout=15,
        )
        geocode_response.raise_for_status()

        locations = geocode_response.json()

        if locations:
            latitude = float(locations[0]["lat"])
            longitude = float(locations[0]["lon"])

            overpass_query = (
                "[out:json][timeout:20];"
                "(node[\"tourism\"~\"attraction|museum|gallery\"]"
                f"(around:15000,{latitude},{longitude});"
                "way[\"tourism\"~\"attraction|museum|gallery\"]"
                f"(around:15000,{latitude},{longitude}););"
                "out center 12;"
            )

            overpass_response = httpx.post(
                "https://overpass-api.de/api/interpreter",
                data={"data": overpass_query},
                timeout=30,
                headers={
                    "User-Agent": "AI-Travel-Planner-Academic-Demo/0.1"
                },
            )
            overpass_response.raise_for_status()

            for element in overpass_response.json().get("elements", []):
                tags = element.get("tags", {})
                name = tags.get("name")

                if not name or name.lower() in seen:
                    continue

                seen.add(name.lower())

                osm_type = element.get("type", "node")
                osm_id = element.get("id")

                attractions.append({
                    "name": name,
                    "category": tags.get("tourism", "attraction"),
                    "entry_fee": _numeric_fee(tags.get("fee")),
                    "currency": "INR",
                    "price_status": (
                        "published_unverified"
                        if _numeric_fee(tags.get("fee")) is not None
                        else "unknown"
                    ),
                    "source_url": (
                        f"https://www.openstreetmap.org/"
                        f"{osm_type}/{osm_id}"
                    ),
                })

                if len(attractions) >= 12:
                    break

    except Exception as exc:
        warnings.append(
            f"OpenStreetMap attraction research unavailable: {exc}"
        )

    # 2. Search specifically for attraction prices.
    interests_text = ", ".join(interests) if interests else "sightseeing"

    queries = [
        f"{destination} tourist attractions entry fees ticket prices",
        f"{destination} {interests_text} places to visit ticket prices",
    ]

    for query in queries:
        try:
            search_results = search_web(query, max_results=4)

        except WebSearchError as exc:
            warnings.append(str(exc))
            continue

        for result in search_results:
            title = (result.get("title") or "").strip()

            if not title or title.lower() in seen:
                continue

            seen.add(title.lower())

            attractions.append({
                "name": title,
                "category": "attraction",
                "entry_fee": None,
                "currency": "INR",
                "price_status": "unknown",
                "source_url": result.get("url"),
            })

    if not attractions:
        warnings.append("No attraction sources were found.")

    return {
        "attractions": attractions,
        "warnings": warnings,
    }
