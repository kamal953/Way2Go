
import asyncio
from pprint import pprint

from agents.master_agent import master_agent
from agents.itinerary_agent import itinerary_agent

from services.route_service import research_routes
from services.transport_service import research_transport
from services.hotel_service import research_hotels
from services.explore_service import research_attractions
from services.budget_calculator import calculate_budget


REQUEST = {
    "origin": "Mathura",
    "destination": "Jaipur",
    "departure_date": "2026-12-15",
    "return_date": "2026-12-18",
    "travellers": 2,
    "budget": 15000,
    "currency": "INR",
    "transportation_preferences": ["Train", "Bus"],
    "accommodation_preference": "Budget",
    "travel_interests": ["Historical places", "Food"]
}


def show_result(title, result):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)
    pprint(result, sort_dicts=False, width=100)


def main():

    # 1. Master agent
    print("\nTESTING MASTER AGENT")
    requirements = master_agent(REQUEST)
    show_result("MASTER AGENT OUTPUT", requirements)

    # 2. Route research (async)
    print("\nTESTING ROUTE SERVICE")
    routes = asyncio.run(
        research_routes(
            requirements["origin"],
            requirements["destination"]
        )
    )
    show_result("ROUTE OUTPUT", routes)

    # 3. Transport research
    print("\nTESTING TRANSPORT SERVICE")
    transport = research_transport(
        requirements["origin"],
        requirements["destination"],
        requirements["transportation_preferences"]
    )
    show_result("TRANSPORT OUTPUT", transport)

    # 4. Hotel research
    print("\nTESTING HOTEL SERVICE")
    hotels = research_hotels(
        requirements["destination"],
        requirements["accommodation_preference"]
    )
    show_result("HOTEL OUTPUT", hotels)

    # 5. Attraction research
    print("\nTESTING EXPLORE SERVICE")
    attractions = research_attractions(
        requirements["destination"],
        requirements["travel_interests"]
    )
    show_result("ATTRACTION OUTPUT", attractions)

    # 6. Budget calculator
    print("\nTESTING BUDGET CALCULATOR")
    budget = calculate_budget(
        requirements,
        transport,
        hotels,
        attractions
    )
    show_result("BUDGET OUTPUT", budget)

    # 7. Itinerary agent
    print("\nTESTING ITINERARY AGENT")
    itinerary = itinerary_agent(
        requirements,
        routes,
        transport,
        hotels,
        attractions,
        budget
    )
    show_result("ITINERARY OUTPUT", itinerary)

    # 8. Validate itinerary
    plans = itinerary.get("travel_plans", [])

    print("\n" + "=" * 60)
    print("ITINERARY VALIDATION")
    print("=" * 60)

    print("Travel plans generated:", len(plans))

    for index, plan in enumerate(plans, start=1):
        print(f"\nPlan {index}: {plan.get('plan_name')}")

        for section in [
            "route",
            "sightseeing",
            "food",
            "accommodation"
        ]:
            items = plan.get(section, [])
            print(f"{section}: {len(items)} items")

    if not plans:
        print("\nFAILED: No structured travel plans generated.")
    else:
        print("\nSUCCESS: Structured travel plans generated.")


if __name__ == "__main__":
    main()
