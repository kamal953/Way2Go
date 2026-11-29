
from typing import Any

import httpx


HEADERS = {
    "User-Agent": "AI-Travel-Planner-Academic-Demo/0.1"
}


async def _geocode(place: str) -> dict[str, Any] | None:
    async with httpx.AsyncClient(
        timeout=15,
        headers=HEADERS,
    ) as client:
        response = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": place,
                "format": "jsonv2",
                "limit": 1,
            },
        )
        response.raise_for_status()

        results = response.json()

        if not results:
            return None

        return {
            "latitude": float(results[0]["lat"]),
            "longitude": float(results[0]["lon"]),
            "display_name": results[0]["display_name"],
        }


async def research_routes(
    origin: str,
    destination: str,
) -> dict[str, Any]:

    warnings: list[str] = []
    routes: list[dict[str, Any]] = []

    try:
        origin_data = await _geocode(origin)
        destination_data = await _geocode(destination)

        if not origin_data or not destination_data:
            return {
                "routes": [],
                "warnings": [
                    "OpenStreetMap could not find the origin or destination."
                ],
            }

        coordinates = (
            f"{origin_data['longitude']},{origin_data['latitude']};"
            f"{destination_data['longitude']},{destination_data['latitude']}"
        )

        async with httpx.AsyncClient(
            timeout=20,
            headers=HEADERS,
        ) as client:
            response = await client.get(
                f"https://router.project-osrm.org/route/v1/driving/{coordinates}",
                params={
                    "overview": "false",
                    "alternatives": "true",
                },
            )
            response.raise_for_status()
            data = response.json()

        if data.get("code") != "Ok":
            raise ValueError("OSRM could not calculate the road route.")

        for index, route in enumerate(data.get("routes", [])[:3], start=1):

            routes.append({
                "name": f"{origin} to {destination}",
                "mode": "Road",
                "route_number": index,
                "distance_km": round(
                    float(route["distance"]) / 1000, 1
                ),
                "duration_hours": round(
                    float(route["duration"]) / 3600, 1
                ),
                "cost": None,
                "currency": "INR",
                "price_status": "unknown",
                "source_url": "https://www.openstreetmap.org/",
            })

        if not routes:
            warnings.append("No road routes were returned by OSRM.")

    except Exception as exc:
        warnings.append(f"Route research unavailable: {exc}")

    return {
        "routes": routes,
        "warnings": warnings,
    }
