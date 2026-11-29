
import os
import math
from datetime import date
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator, model_validator

from workflow.travel_graph import build_travel_graph


load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="AI Travel Planner",
    description="Simple AI-powered trip planning API",
    version="0.1.0",
    lifespan=lifespan,
)

frontend_origin = os.getenv(
    "FRONTEND_ORIGIN",
    "http://localhost:5173",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TripRequest(BaseModel):
    origin: str = Field(min_length=2)
    destination: str = Field(min_length=2)

    departure_date: str
    return_date: str

    travellers: int = Field(gt=0)
    budget: float = Field(gt=0)

    currency: str = "INR"

    transportation_preferences: list[str] = Field(
        default_factory=list
    )

    accommodation_preference: str = "Not specified"

    travel_interests: list[str] = Field(
        default_factory=list
    )

    @field_validator("departure_date", "return_date")
    @classmethod
    def validate_iso_date(cls, value: str) -> str:
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(
                "Dates must use YYYY-MM-DD format."
            ) from exc

        return value

    @field_validator("budget")
    @classmethod
    def validate_budget(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("Budget must be a finite number.")

        return value

    @model_validator(mode="after")
    def validate_dates(self):
        departure = date.fromisoformat(self.departure_date)
        returning = date.fromisoformat(self.return_date)

        if returning < departure:
            raise ValueError(
                "Return date must be on or after departure date."
            )

        return self


travel_graph = build_travel_graph()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/workflow/run")
def run_workflow(request: TripRequest):
    try:
        result = travel_graph.invoke({
            "request": request.model_dump(),
            "warnings": [],
        })

        final_plan = result.get("final_plan")

        if not isinstance(final_plan, dict):
            raise RuntimeError(
                "Workflow did not produce a valid final plan."
            )

        return final_plan

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Travel planning failed. Check the backend logs.",
        )
