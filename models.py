"""Request/response schemas for the trip planner API."""

from datetime import date

from pydantic import BaseModel


class TripRequest(BaseModel):
    destination: str
    start_date: date
    end_date: date
