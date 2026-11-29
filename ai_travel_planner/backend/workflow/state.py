
from typing import Any, TypedDict


class TravelState(TypedDict, total=False):
    # Original user input
    request: dict[str, Any]

    # Extracted trip requirements
    requirements: dict[str, Any]

    # Research results
    routes: dict[str, Any]
    transport: dict[str, Any]
    hotels: dict[str, Any]
    attractions: dict[str, Any]

    # Budget calculation
    budget: dict[str, Any]

    # AI-generated structured alternatives
    itinerary: dict[str, Any]

    # Final validated response
    final_plan: dict[str, Any]

    # Combined references and warnings
    sources: list[str]
    warnings: list[str]
