
from datetime import date
from typing import Any


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)
        return number if number >= 0 else None
    except (TypeError, ValueError):
        return None


def _get_cost(item: dict, *fields: str) -> float | None:
    """Read a price from any supported research field."""

    for field in fields:
        value = _number(item.get(field))
        if value is not None:
            return value

    return None


def _get_nights(requirements: dict) -> int | None:
    try:
        departure = date.fromisoformat(
            str(requirements["departure_date"])
        )
        returned = date.fromisoformat(
            str(requirements["return_date"])
        )

        return max((returned - departure).days, 0)

    except (KeyError, ValueError, TypeError):
        return None


def calculate_plan_budget(
    plan: dict[str, Any],
    requirements: dict[str, Any],
) -> dict[str, Any]:

    travellers = int(requirements.get("travellers", 1))
    nights = _get_nights(requirements)

    sections = [
        "route",
        "sightseeing",
        "food",
        "accommodation",
    ]

    known_total = 0.0
    unknown_items = []
    breakdown = {}

    for section in sections:
        section_total = 0.0
        section_unknown = []

        for item in plan.get(section, []):
            if not isinstance(item, dict):
                continue

            cost = _get_cost(item, "cost", "price", "entry_fee")

            if cost is None:
                section_unknown.append(
                    item.get("name", "Unknown item")
                )
                continue

            cost_unit = str(
                item.get("cost_unit")
                or item.get("price_unit")
                or "per person"
            ).lower()

            if cost_unit == "per person":
                cost *= travellers

            elif cost_unit in {"per night", "per room per night"}:
                if nights is None:
                    section_unknown.append(
                        item.get("name", "Unknown item")
                    )
                    continue
                cost *= nights

            elif cost_unit == "per person per night":
                if nights is None:
                    section_unknown.append(
                        item.get("name", "Unknown item")
                    )
                    continue
                cost *= travellers * nights

            # "total stay" and other fixed-total costs
            # are added once without multiplication.

            section_total += cost

        breakdown[section] = {
            "amount": round(section_total, 2),
            "unknown_items": section_unknown,
        }

        known_total += section_total
        unknown_items.extend(section_unknown)

    return {
        "currency": requirements.get("currency", "INR"),
        "travellers": travellers,
        "nights": nights,
        "breakdown": breakdown,
        "known_subtotal": round(known_total, 2),
        "unknown_items": unknown_items,
        "total_cost": (
            round(known_total, 2)
            if not unknown_items
            else None
        ),
    }


def calculate_budget(
    requirements: dict[str, Any],
    transport: dict[str, Any],
    hotels: dict[str, Any],
    attractions: dict[str, Any],
) -> dict[str, Any]:

    travellers = int(requirements.get("travellers", 1))
    total_budget = float(requirements.get("budget", 0))
    nights = _get_nights(requirements)

    breakdown = {
        "transportation": {
            "amount": None,
            "status": "unknown",
        },
        "accommodation": {
            "amount": None,
            "status": "unknown",
        },
        "food": {
            "amount": None,
            "status": "unknown",
        },
        "attractions": {
            "amount": None,
            "status": "unknown",
        },
        "local_transport": {
            "amount": None,
            "status": "unknown",
        },
    }

    # Transport: use the first researched option with a known fare.
    for option in transport.get("options", []):
        cost = _get_cost(option, "cost", "price")

        if cost is None:
            continue

        cost_unit = option.get("cost_unit", "per person")

        if cost_unit == "per person":
            cost *= travellers

        breakdown["transportation"] = {
            "amount": round(cost, 2),
            "status": option.get(
                "price_status", "unknown"
            ),
        }
        break

    # Accommodation: calculate the cost for the stay.
    for option in hotels.get("options", []):
        cost = _get_cost(option, "price", "cost")

        if cost is None:
            continue

        price_unit = str(
            option.get("price_unit", "per night")
        ).lower()

        if price_unit == "per night":
            if nights is None:
                continue
            cost *= nights

        breakdown["accommodation"] = {
            "amount": round(cost, 2),
            "status": option.get(
                "price_status", "unknown"
            ),
        }
        break

    # Attractions: sum known entry fees for all travellers.
    fees = []

    for attraction in attractions.get("attractions", []):
        fee = _get_cost(attraction, "entry_fee", "cost", "price")

        if fee is not None:
            fees.append(fee * travellers)

    if fees:
        breakdown["attractions"] = {
            "amount": round(sum(fees), 2),
            "status": "published_unverified",
        }

    known_total = sum(
        item["amount"]
        for item in breakdown.values()
        if item["amount"] is not None
    )

    unknown_categories = [
        name
        for name, item in breakdown.items()
        if item["amount"] is None
    ]

    return {
        "currency": requirements.get("currency", "INR"),
        "budget": total_budget,
        "travellers": travellers,
        "nights": nights,
        "breakdown": breakdown,
        "known_subtotal": round(known_total, 2),
        "unknown_categories": unknown_categories,
        "remaining_budget": (
            round(total_budget - known_total, 2)
            if not unknown_categories
            else None
        ),
        "budget_status": (
            "incomplete"
            if unknown_categories
            else (
                "within_budget"
                if known_total <= total_budget
                else "over_budget"
            )
        ),
    }
