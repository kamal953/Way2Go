
import json
from datetime import date
from typing import Any

from langchain_core.prompts import ChatPromptTemplate

from agents.model import get_groq_model


# --------------------------------------------------
# 1. JSON EXTRACTION
# --------------------------------------------------


def extract_json(content):
    if not isinstance(content, str):
        raise ValueError("Model response is not a string.")

    content = content.strip()

    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        if content.endswith("```"):
            content = content[:-3].strip()

    start = content.find("{")

    if start == -1:
        raise ValueError("No JSON object found in model response.")

    try:
        parsed, _ = json.JSONDecoder().raw_decode(content[start:])
    except json.JSONDecodeError as e:
        raise ValueError(
            "Model returned incomplete or invalid JSON. "
            "The response may have been truncated."
        ) from e

    if not isinstance(parsed, dict):
        raise ValueError("Model response must be a JSON object.")

    return parsed


def get_response_text(content: Any) -> str:
    """Convert model response content into text."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []

        for block in content:
            if isinstance(block, dict):
                text_parts.append(block.get("text", ""))

            elif hasattr(block, "text"):
                text_parts.append(block.text)

            else:
                text_parts.append(str(block))

        return "\n".join(text_parts)

    return str(content)


# --------------------------------------------------
# 2. RESEARCH DATA
# --------------------------------------------------

def compact_research(data: Any, max_items: int = 5) -> Any:
    """Reduce research data before sending it to the LLM."""

    if isinstance(data, str):
        return data[:400]

    if isinstance(data, list):
        return [
            compact_research(item, max_items)
            for item in data[:max_items]
        ]

    if isinstance(data, dict):
        return {
            key: compact_research(value, max_items)
            for key, value in data.items()
        }

    return data


def get_numeric_cost(item: dict[str, Any]) -> float | None:
    """Extract a numeric price from research."""

    for key in ["cost", "price", "entry_fee"]:
        value = item.get(key)

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if value >= 0:
                return float(value)

    return None


def build_research_candidates(
    routes: dict[str, Any],
    transport: dict[str, Any],
    hotels: dict[str, Any],
    attractions: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:

    candidates = {
        "route": [],
        "sightseeing": [],
        "food": [],
        "accommodation": [],
    }

    # Transport research.
    for item in transport.get("options", []):
        if not isinstance(item, dict) or not item.get("name"):
            continue

        cost = get_numeric_cost(item)

        candidates["route"].append({
            "name": item["name"],
            "mode": item.get("mode"),
            "cost": cost,
            "cost_unit": item.get("cost_unit", "per person"),
            "price_type": "published" if cost is not None else "unknown",
            "source_url": item.get("source_url"),
        })

    # Road route research.
    for item in routes.get("routes", []):
        if not isinstance(item, dict) or not item.get("name"):
            continue

        cost = get_numeric_cost(item)

        candidates["route"].append({
            "name": item["name"],
            "mode": item.get("mode", "Road"),
            "cost": cost,
            "cost_unit": item.get("cost_unit", "per person"),
            "price_type": "published" if cost is not None else "unknown",
            "source_url": item.get("source_url"),
            "distance_km": item.get("distance_km"),
            "duration_hours": item.get("duration_hours"),
        })

    # Hotel research.
    for item in hotels.get("options", []):
        if not isinstance(item, dict) or not item.get("name"):
            continue

        cost = get_numeric_cost(item)

        candidates["accommodation"].append({
            "name": item["name"],
            "cost": cost,
            "cost_unit": item.get("price_unit", "per night"),
            "price_type": "published" if cost is not None else "unknown",
            "source_url": item.get("source_url"),
        })

    # Attraction research.
    for item in attractions.get("attractions", []):
        if not isinstance(item, dict) or not item.get("name"):
            continue

        cost = get_numeric_cost(item)

        candidates["sightseeing"].append({
            "name": item["name"],
            "cost": cost,
            "cost_unit": "per person",
            "price_type": "published" if cost is not None else "unknown",
            "source_url": item.get("source_url"),
        })

    return candidates


# --------------------------------------------------
# 3. PLAN COST CALCULATOR
# --------------------------------------------------

def calculate_plan_cost(
    plan: dict[str, Any],
    requirements: dict[str, Any],
) -> dict[str, Any]:
    """Calculate the estimated cost for the complete trip."""

    travellers = max(1, int(requirements.get("travellers", 1)))

    try:
        departure = date.fromisoformat(
            requirements["departure_date"]
        )

        returning = date.fromisoformat(
            requirements["return_date"]
        )

        nights = max(0, (returning - departure).days)

    except (KeyError, ValueError, TypeError):
        nights = 0

    days = nights + 1

    sections = [
        "route",
        "sightseeing",
        "food",
        "accommodation",
    ]

    known_total = 0.0
    unknown_items = []

    for section in sections:
        for item in plan.get(section, []):

            cost = item.get("cost")

            if (
                not isinstance(cost, (int, float))
                or isinstance(cost, bool)
            ):
                unknown_items.append(
                    item.get("name", "Unknown item")
                )
                continue

            unit = str(
                item.get("cost_unit", "per person")
            ).lower().strip()

            if unit == "per person":
                calculated_cost = cost * travellers

            elif unit == "per person per day":
                calculated_cost = cost * travellers * days

            elif unit == "per person per night":
                calculated_cost = cost * travellers * nights

            elif unit in [
                "per night",
                "per room per night",
            ]:
                calculated_cost = cost * nights

            elif unit in [
                "total stay",
                "total trip",
                "fixed",
            ]:
                calculated_cost = cost

            elif unit == "per day":
                calculated_cost = cost * days

            else:
                calculated_cost = cost

            known_total += calculated_cost

    plan["known_subtotal"] = round(known_total, 2)
    plan["unknown_cost_items"] = unknown_items

    plan["total_cost"] = (
        round(known_total, 2)
        if not unknown_items
        else None
    )

    plan["currency"] = requirements.get("currency", "INR")

    return plan


# --------------------------------------------------
# 4. NORMALIZE AI-GENERATED PLANS
# --------------------------------------------------

def normalize_plan(
    plan: dict[str, Any],
    candidates: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:

    sections = [
        "route",
        "sightseeing",
        "food",
        "accommodation",
    ]

    for section in sections:

        normalized_items = []

        for item in plan.get(section, []):

            if not isinstance(item, dict):
                continue

            candidate_index = item.get("research_index")

            # Researched recommendation.
            if (
                isinstance(candidate_index, int)
                and not isinstance(candidate_index, bool)
                and 0 <= candidate_index < len(candidates[section])
            ):

                original = candidates[section][candidate_index].copy()

                # Use an AI estimate if research has no price.
                if original.get("cost") is None:

                    estimated_cost = item.get("cost")

                    if (
                        isinstance(estimated_cost, (int, float))
                        and not isinstance(estimated_cost, bool)
                        and estimated_cost >= 0
                    ):
                        original["cost"] = estimated_cost
                        original["price_type"] = "estimated"

                    # Preserve the AI's unit if it supplied one.
                    original["cost_unit"] = item.get(
                        "cost_unit",
                        original.get("cost_unit", "per person"),
                    )

                normalized_items.append(original)
                continue

            # AI-generated recommendation.
            name = item.get("name")

            if not isinstance(name, str) or not name.strip():
                continue

            cost = item.get("cost")

            if (
                not isinstance(cost, (int, float))
                or isinstance(cost, bool)
                or cost < 0
            ):
                cost = None

            normalized_items.append({
                "name": name,
                "mode": item.get("mode"),
                "cost": cost,
                "cost_unit": item.get(
                    "cost_unit",
                    "per person",
                ),
                "price_type": (
                    "estimated" if cost is not None else "unknown"
                ),
                "source_url": None,
            })

        plan[section] = normalized_items

    return plan


# --------------------------------------------------
# 5. WARNING COLLECTION
# --------------------------------------------------

def collect_warnings(
    *results: dict[str, Any],
) -> list[str]:

    warnings = []

    for result in results:
        for warning in result.get("warnings", []):
            if warning and warning not in warnings:
                warnings.append(warning)

    return warnings


# --------------------------------------------------
# 6. ITINERARY AGENT
# --------------------------------------------------

def itinerary_agent(
    requirements: dict[str, Any],
    routes: dict[str, Any],
    transport: dict[str, Any],
    hotels: dict[str, Any],
    attractions: dict[str, Any],
    budget: dict[str, Any],
) -> dict[str, Any]:

    candidates = build_research_candidates(
        routes,
        transport,
        hotels,
        attractions,
    )

    research_context = {
        "user_requirements": requirements,
        "route_research": compact_research(routes, 3),
        "transport_research": compact_research(transport, 4),
        "hotel_research": compact_research(hotels, 4),
        "attraction_research": compact_research(attractions, 6),
        "budget_information": budget,
    }

    # Add indexes to researched recommendations.
    indexed_candidates = {
        section: [
            {
                "research_index": index,
                **item,
            }
            for index, item in enumerate(items)
        ]
        for section, items in candidates.items()
    }

    # --------------------------------------------------
    # PROMPT
    # --------------------------------------------------

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
You are an intelligent AI travel planner.

Create exactly 3 alternative travel plans.

The user wants complete, practical travel plans.
You may generate suitable recommendations and estimate prices
when research information is missing.

RULES:

1. Prefer suitable researched recommendations.
2. Use research_index for every recommendation selected from research.
3. Never invent a research_index.
4. You may recommend real-world hotels if research is insufficient.
5. You may recommend popular attractions if research is insufficient.
6. You may suggest local dishes and restaurants if food research is missing.
7. Include both outbound and return journeys.
8. Include suitable local transportation.
9. Estimate reasonable prices when exact prices are unavailable.
10. Use price_type "estimated" for estimated prices.
11. Use price_type "published" for researched prices.
12. Do not leave sections empty unnecessarily.
13. Do not invent source URLs.
14. Keep names short.
15. Do not write paragraphs or day-wise schedules.
16. Make all three plans meaningfully different.

PLAN STRUCTURE:

- Route: maximum 2 items (outbound and return).
- Sightseeing: maximum 3 items.
- Food: maximum 2 items.
- Accommodation: maximum 1 item.

For researched items:
- Include research_index.
- Preserve the researched name.
- Do not change researched prices.

For AI-generated items:
- Do not include research_index.
- Include name, mode if applicable, cost, cost_unit and price_type.
- Use price_type "estimated" for estimated prices.
- Do not include source_url.

PRICE UNITS:

Use one of:
- "per person"
- "per person per day"
- "per person per night"
- "per night"
- "total stay"
- "fixed"

RETURN VALID JSON ONLY.

Use this structure:

{{
  "travel_plans": [
    {{
      "plan_name": "Budget Plan",
      "route": [
        {{
          "research_index": 0
        }},
        {{
          "name": "Jaipur to Mathura",
          "mode": "Train",
          "cost": 450,
          "cost_unit": "per person",
          "price_type": "estimated"
        }}
      ],
      "sightseeing": [
        {{
          "name": "Amber Fort",
          "cost": 100,
          "cost_unit": "per person",
          "price_type": "estimated"
        }}
      ],
      "food": [
        {{
          "name": "Rajasthani Thali",
          "cost": 200,
          "cost_unit": "per person",
          "price_type": "estimated"
        }}
      ],
      "accommodation": [
        {{
          "name": "Budget Hotel",
          "cost": 1500,
          "cost_unit": "per night",
          "price_type": "estimated"
        }}
      ]
    }}
  ],
  "assumptions": [],
  "warnings": []
}}
"""
        ),
        (
            "human",
            """
Trip requirements:
{requirements}

Available research:
{research}

Indexed research candidates:
{candidates}

Budget information:
{budget}

Generate exactly 3 alternative travel plans.
"""
        ),
    ])

    # --------------------------------------------------
    # CALL MODEL
    # --------------------------------------------------

    try:

        model = get_groq_model()

        response = model.invoke(
            prompt.format_messages(
                requirements=json.dumps(
                    requirements,
                    ensure_ascii=False,
                    default=str,
                ),
                research=json.dumps(
                    research_context,
                    ensure_ascii=False,
                    default=str,
                ),
                candidates=json.dumps(
                    indexed_candidates,
                    ensure_ascii=False,
                    default=str,
                ),
                budget=json.dumps(
                    budget,
                    ensure_ascii=False,
                    default=str,
                ),
            )
        )

        content = get_response_text(response.content)

        print("\n========== GROQ DEBUG ==========")
        print("Finish reason:", response.response_metadata.get("finish_reason"))
        print("Response length:", len(content))
        print("Response metadata:", response.response_metadata)
        print("Response ending:", repr(content[-300:]))

        print("\n========== RAW GROQ RESPONSE ==========")
        print(content)
        print("\n========== RAW GROQ RESPONSE ==========")
        print(content)

        parsed = extract_json(content)

        print("\n========== PARSED JSON ==========")
        print(json.dumps(parsed, indent=2, ensure_ascii=False))

        print("\n========== RESPONSE KEYS ==========")
        print(list(parsed.keys()) if isinstance(parsed, dict) else type(parsed))


        # Support alternative response keys.
        if "travel_plans" not in parsed:

            if isinstance(parsed.get("plans"), list):
                parsed["travel_plans"] = parsed["plans"]

            elif isinstance(parsed.get("itineraries"), list):
                parsed["travel_plans"] = parsed["itineraries"]

        # Handle one plan returned as an object.
        if isinstance(parsed.get("travel_plans"), dict):
            parsed["travel_plans"] = [
                parsed["travel_plans"]
            ]

        if not isinstance(parsed.get("travel_plans"), list):
            raise ValueError(
                "Groq did not return a valid travel_plans list."
            )

        # --------------------------------------------------
        # NORMALIZE AND CALCULATE PLANS
        # --------------------------------------------------

        travel_plans = []

        for index, plan in enumerate(
            parsed["travel_plans"][:3],
            start=1,
        ):

            if not isinstance(plan, dict):
                continue

            for section in [
                "route",
                "sightseeing",
                "food",
                "accommodation",
            ]:
                if not isinstance(plan.get(section), list):
                    plan[section] = []

            plan = normalize_plan(plan, candidates)

            if not plan.get("plan_name"):
                plan["plan_name"] = f"Plan {index}"

            plan = calculate_plan_cost(
                plan,
                requirements,
            )

            travel_plans.append(plan)

        if not travel_plans:
            raise ValueError(
                "The model returned no usable travel plans."
            )

        # --------------------------------------------------
        # WARNINGS AND ASSUMPTIONS
        # --------------------------------------------------

        warnings = collect_warnings(
            routes,
            transport,
            hotels,
            attractions,
        )

        warnings.extend(
            warning
            for warning in parsed.get("warnings", [])
            if isinstance(warning, str)
            and warning not in warnings
        )

        assumptions = parsed.get("assumptions", [])

        if not isinstance(assumptions, list):
            assumptions = []

        return {
            "travel_plans": travel_plans,
            "assumptions": assumptions,
            "warnings": warnings,
        }

    except Exception as exc:

        raise RuntimeError(
            f"Itinerary generation error: {exc}"
        ) from exc
