
import asyncio
from typing import Any

from langgraph.graph import END, StateGraph

from agents.master_agent import master_agent
from agents.itinerary_agent import itinerary_agent
from agents.final_review_agent import final_review_agent

from services.route_service import research_routes
from services.transport_service import research_transport
from services.hotel_service import research_hotels
from services.explore_service import research_attractions
from services.budget_calculator import calculate_budget

from workflow.state import TravelState


def master_node(state: TravelState) -> dict[str, Any]:
    request = state["request"]
    warnings = list(state.get("warnings", []))

    try:
        requirements = master_agent(request)

    except Exception as exc:
        requirements = dict(request)
        warnings.append(f"Requirement extraction failed: {exc}")

    return {
        "requirements": requirements,
        "warnings": warnings,
    }


def route_node(state: TravelState) -> dict[str, Any]:
    requirements = state["requirements"]

    result = asyncio.run(
        research_routes(
            str(requirements.get("origin", "")),
            str(requirements.get("destination", "")),
        )
    )

    return {
        "routes": result,
        "warnings": (
            list(state.get("warnings", []))
            + result.get("warnings", [])
        ),
    }


def transport_node(state: TravelState) -> dict[str, Any]:
    requirements = state["requirements"]

    result = research_transport(
        str(requirements.get("origin", "")),
        str(requirements.get("destination", "")),
        list(requirements.get("transportation_preferences", [])),
    )

    return {
        "transport": result,
        "warnings": (
            list(state.get("warnings", []))
            + result.get("warnings", [])
        ),
    }


def hotel_node(state: TravelState) -> dict[str, Any]:
    requirements = state["requirements"]

    result = research_hotels(
        str(requirements.get("destination", "")),
        str(requirements.get("accommodation_preference", "Not specified")),
    )

    return {
        "hotels": result,
        "warnings": (
            list(state.get("warnings", []))
            + result.get("warnings", [])
        ),
    }


def explore_node(state: TravelState) -> dict[str, Any]:
    requirements = state["requirements"]

    result = research_attractions(
        str(requirements.get("destination", "")),
        list(requirements.get("travel_interests", [])),
    )

    return {
        "attractions": result,
        "warnings": (
            list(state.get("warnings", []))
            + result.get("warnings", [])
        ),
    }


def budget_node(state: TravelState) -> dict[str, Any]:
    result = calculate_budget(
        state["requirements"],
        state.get("transport", {}),
        state.get("hotels", {}),
        state.get("attractions", {}),
    )

    return {
        "budget": result,
        "warnings": (
            list(state.get("warnings", []))
            + result.get("warnings", [])
        ),
    }


def itinerary_node(state: TravelState) -> dict[str, Any]:
    requirements = state["requirements"]
    warnings = list(state.get("warnings", []))

    try:
        result = itinerary_agent(
            requirements,
            state.get("routes", {}),
            state.get("transport", {}),
            state.get("hotels", {}),
            state.get("attractions", {}),
            state.get("budget", {}),
        )

        warnings.extend(result.get("warnings", []))

    except Exception as exc:
        error_message = f"Itinerary generation failed: {exc}"

        result = {
            "travel_plans": [],
            "assumptions": [],
            "warnings": [error_message],
        }

        warnings.append(error_message)

    return {
        "itinerary": result,
        "warnings": warnings,
    }


def final_review_node(state: TravelState) -> dict[str, Any]:
    try:
        result = final_review_agent(state)

        warnings = (
            list(state.get("warnings", []))
            + result.get("warnings", [])
        )

        result["warnings"] = list(dict.fromkeys(warnings))

    except Exception as exc:
        error_message = f"Final review failed: {exc}"

        result = {
            "travel_plans": state.get("itinerary", {}).get(
                "travel_plans", []
            ),
            "assumptions": state.get("itinerary", {}).get(
                "assumptions", []
            ),
            "sources": state.get("sources", []),
            "warnings": (
                list(state.get("warnings", [])) + [error_message]
            ),
        }

    return {"final_plan": result}


def build_travel_graph():
    graph = StateGraph(TravelState)

    graph.add_node("master", master_node)
    graph.add_node("route_research", route_node)
    graph.add_node("transport_research", transport_node)
    graph.add_node("hotel_research", hotel_node)
    graph.add_node("explore_research", explore_node)
    graph.add_node("budget_calculation", budget_node)
    graph.add_node("itinerary_generation", itinerary_node)
    graph.add_node("final_review", final_review_node)

    graph.set_entry_point("master")

    graph.add_edge("master", "route_research")
    graph.add_edge("route_research", "transport_research")
    graph.add_edge("transport_research", "hotel_research")
    graph.add_edge("hotel_research", "explore_research")
    graph.add_edge("explore_research", "budget_calculation")
    graph.add_edge("budget_calculation", "itinerary_generation")
    graph.add_edge("itinerary_generation", "final_review")
    graph.add_edge("final_review", END)

    return graph.compile()
