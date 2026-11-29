
import json
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from agents.model import describe_groq_error, get_groq_model
from agents.itinerary_agent import extract_json


class TripRequirements(BaseModel):
    origin: str
    destination: str
    departure_date: str
    return_date: str
    travellers: int = Field(gt=0)
    budget: float = Field(gt=0)
    currency: str = "INR"

    transportation_preferences: list[str] = Field(default_factory=list)
    accommodation_preference: str = "Not specified"
    travel_interests: list[str] = Field(default_factory=list)


def master_agent(request: dict[str, Any]) -> dict[str, Any]:

    prompt = """
You are a travel requirement extraction agent.

Extract the user's travel requirements into JSON.

Rules:
1. Do not research or recommend anything.
2. Do not invent missing information.
3. Preserve the user's dates, budget and preferences.
4. Use empty lists for missing list fields.
5. Use "Not specified" for missing accommodation preference.
6. Return only valid JSON.

Required structure:

{
    "origin": "string",
    "destination": "string",
    "departure_date": "string",
    "return_date": "string",
    "travellers": 1,
    "budget": 10000,
    "currency": "INR",
    "transportation_preferences": [],
    "accommodation_preference": "Not specified",
    "travel_interests": []
}
"""

    try:
        model = get_groq_model()

        response = model.invoke([
            ("system", prompt),
            (
                "human",
                "Extract requirements from this request:\n"
                + json.dumps(request, ensure_ascii=False, default=str)
            )
        ])

        parsed = extract_json(str(response.content))

        validated = TripRequirements.model_validate(parsed)

        return validated.model_dump()

    except ValidationError as exc:
        raise RuntimeError(
            f"Master Agent response did not match trip requirements: {exc}"
        ) from exc

    except Exception as exc:
        raise RuntimeError(
            f"Master Agent error: {describe_groq_error(exc)}"
        ) from exc
