
import re
from typing import Any

from tools.web_search import WebSearchError, search_web


def _extract_fare(text: str) -> float | None:
    """Extract an explicitly published INR fare."""
    patterns = [
        r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)",
        r"([\d,]+(?:\.\d{1,2})?)\s*(?:INR|rupees)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                pass

    return None


def _detect_mode(title: str, content: str) -> str | None:
    text = f"{title} {content}".lower()

    if any(word in text for word in ["train", "railway", "rail"]):
        return "Train"

    if any(word in text for word in ["bus", "bus service"]):
        return "Bus"

    if any(word in text for word in ["flight", "airline", "airport"]):
        return "Flight"

    if any(word in text for word in ["taxi", "cab", "car rental"]):
        return "Cab"

    return None


def research_transport(
    origin: str,
    destination: str,
    preferences: list[str],
) -> dict[str, Any]:

    options: list[dict[str, Any]] = []
    warnings: list[str] = []

    modes = preferences or ["Train", "Bus"]

    for mode in modes:
        query = (
            f"{mode} from {origin} to {destination} India "
            f"official fare ticket price schedule"
        )

        try:
            results = search_web(query, max_results=5)

        except WebSearchError as exc:
            warnings.append(f"{mode} search failed: {exc}")
            continue

        for result in results:
            title = result.get("title", "")
            content = result.get("content", "")
            url = result.get("url", "")

            detected_mode = _detect_mode(title, content)

            # Ignore results unrelated to the requested transport mode.
            if detected_mode != mode:
                continue

            combined_text = f"{title} {content}".lower()

            # Reject results that clearly describe the reverse journey.
            if (
                origin.lower() in combined_text
                and destination.lower() not in combined_text
            ):
                continue

            fare = _extract_fare(f"{title} {content}")

            options.append({
                "name": title or f"{mode} option",
                "mode": mode,
                "origin": origin,
                "destination": destination,
                "cost": fare,
                "cost_unit": "per person",
                "currency": "INR",
                "price_status": (
                    "published_unverified" if fare is not None else "unknown"
                ),
                "availability_status": "unconfirmed",
                "source_url": url,
            })

    # Remove duplicate search results.
    unique_options = []
    seen_urls = set()

    for option in options:
        url = option["source_url"]

        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_options.append(option)

    if not unique_options:
        warnings.append(
            "No relevant transport options with matching transport modes were found."
        )

    warnings.append(
        "Fares, schedules and availability must be verified with the provider."
    )

    return {
        "options": unique_options,
        "warnings": warnings,
    }
