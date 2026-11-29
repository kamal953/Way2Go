from datetime import date
from typing import Any
from urllib.parse import urlparse


def _valid_url(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False

    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _deduplicate(items: list) -> list[dict[str, Any]]:
    unique = []
    seen = set()

    for item in items:
        if not isinstance(item, dict):
            continue

        key = str(
            item.get("name")
            or item.get("title")
            or item.get("source_url")
            or ""
        ).strip().lower()

        if key and key not in seen:
            seen.add(key)
            unique.append(item)

    return unique



def _calculate_plan_cost(
    plan: dict[str, Any],
    warnings: list,
    requirements: dict[str, Any]
) -> None:
    """Calculate total plan cost using travellers and trip duration."""

    travellers = max(1, int(requirements.get("travellers") or 1))

    try:
        departure = date.fromisoformat(requirements["departure_date"])
        end_date = date.fromisoformat(requirements["return_date"])
        days = max(1, (end_date - departure).days)
        nights = max(1, days)
    except (ValueError, TypeError, KeyError):
        days = 1
        nights = 1

    sections = [
        "route",
        "sightseeing",
        "food",
        "accommodation",
    ]

    known_total = 0
    unknown_items = []

    for section in sections:
        items = plan.get(section, [])

        if not isinstance(items, list):
            warnings.append(
                f"Invalid '{section}' section in "
                f"{plan.get('plan_name', 'travel plan')}."
            )
            plan[section] = []
            continue

        for item in items:
            if not isinstance(item, dict):
                continue

            cost = item.get("cost")

            if (
                isinstance(cost, (int, float))
                and not isinstance(cost, bool)
                and cost >= 0
            ):
                unit = str(item.get("cost_unit") or "").lower().strip()

                if unit in {"per person", "per person per trip"}:
                    multiplier = travellers

                elif unit in {"per person per day", "per person/day"}:
                    multiplier = travellers * days

                elif unit in {"per person per night", "per person/night"}:
                    multiplier = travellers * nights

                elif unit in {"per night", "per room per night"}:
                    multiplier = nights

                else:
                    # Fixed price or total stay.
                    multiplier = 1

                known_total += cost * multiplier

            else:
                item["cost"] = None
                unknown_items.append(
                    item.get("name", "Unknown item")
                )

            # Validate source URL.
            url = item.get("source_url")

            if url is not None and not _valid_url(url):
                warnings.append(
                    f"Invalid source URL removed from "
                    f"{item.get('name', 'item')}."
                )
                item["source_url"] = None

    plan["known_subtotal"] = round(known_total, 2)
    plan["unknown_cost_items"] = unknown_items

    plan["total_cost"] = (
        round(known_total, 2)
        if not unknown_items
        else None
    )


def final_review_agent(state: dict[str, Any]) -> dict[str, Any]:

    warnings = list(state.get("warnings") or [])
    requirements = state.get("requirements", {})

    # Validate user requirements.
    required_fields = [
        "origin",
        "destination",
        "departure_date",
        "return_date",
        "travellers",
        "budget",
    ]

    missing = [
        field
        for field in required_fields
        if requirements.get(field) in (None, "", 0)
    ]

    if missing:
        warnings.append(
            "Missing travel information: " + ", ".join(missing)
        )

    # Clean research results.
    routes = dict(state.get("routes") or {})
    routes["routes"] = _deduplicate(routes.get("routes", []))

    transport = dict(state.get("transport") or {})
    transport["options"] = _deduplicate(
        transport.get("options", [])
    )

    hotels = dict(state.get("hotels") or {})
    hotels["options"] = _deduplicate(
        hotels.get("options", [])
    )

    attractions = dict(state.get("attractions") or {})
    attractions["attractions"] = _deduplicate(
        attractions.get("attractions", [])
    )

    # Validate research source URLs.
    sources = []

    recommendation_groups = [
        routes["routes"],
        transport["options"],
        hotels["options"],
        attractions["attractions"],
    ]

    for group in recommendation_groups:
        for item in group:
            url = item.get("source_url")

            if url:
                if _valid_url(url):
                    sources.append(url)
                else:
                    warnings.append(
                        f"Invalid source URL removed: {url}"
                    )
                    item["source_url"] = None

    # Check research price statuses.
    for section_name, section, item_key in [
        ("transport", transport, "options"),
        ("hotels", hotels, "options"),
        ("attractions", attractions, "attractions"),
    ]:
        for item in section.get(item_key, []):
            if item.get("price_status") not in {
                "verified_live",
                "published_unverified",
                "estimated",
                "unknown",
            }:
                warnings.append(
                    f"Unsupported price status found in {section_name}."
                )

    # Check budget status from the budget calculator.
    budget = state.get("budget") or {}

    if budget.get("budget_status") == "over_budget":
        warnings.append(
            "Estimated trip cost is above the supplied budget."
        )

    # Validate new travel plan structure.
    itinerary = dict(state.get("itinerary") or {})

    if not isinstance(itinerary.get("travel_plans"), list):
        warnings.append(
            "Travel plans are missing or invalid."
        )
        itinerary["travel_plans"] = []

    if not itinerary["travel_plans"]:
        warnings.append(
            "No travel plans were generated."
        )

    # Validate each plan.
    valid_plans = []

    for plan in itinerary["travel_plans"]:
        if not isinstance(plan, dict):
            warnings.append("Invalid travel plan removed.")
            continue

        required_sections = [
            "route",
            "sightseeing",
            "food",
            "accommodation",
        ]

        for section in required_sections:
            if not isinstance(plan.get(section), list):
                warnings.append(
                    f"Missing or invalid '{section}' in "
                    f"{plan.get('plan_name', 'travel plan')}."
                )
                plan[section] = []

        # Recalculate prices instead of trusting model totals.
        _calculate_plan_cost(plan, warnings, requirements)

        # Collect source URLs from plan items.
        for section in required_sections:
            for item in plan[section]:
                url = item.get("source_url")

                if url and _valid_url(url):
                    sources.append(url)

        valid_plans.append(plan)

    itinerary["travel_plans"] = valid_plans

    # Include agent warnings and assumptions.
    itinerary_warnings = itinerary.get("warnings", [])

    if isinstance(itinerary_warnings, list):
        warnings.extend(
            warning for warning in itinerary_warnings
            if isinstance(warning, str)
        )

    # Include any additional itinerary sources.
    for url in itinerary.get("sources", []):
        if _valid_url(url):
            sources.append(url)
        else:
            warnings.append(
                f"Invalid itinerary source URL removed: {url}"
            )

    itinerary["sources"] = sorted(set(
        url for url in sources if _valid_url(url)
    ))

    return {
        "requirements": requirements,
        "routes": routes,
        "transport": transport,
        "hotels": hotels,
        "attractions": attractions,
        "budget": budget,
        "itinerary": itinerary,
        "sources": itinerary["sources"],
        "warnings": sorted(set(warnings)),
    }
