"""Request/response schemas for the trip planner API."""

from datetime import date

from pydantic import BaseModel


class TripRequest(BaseModel):
    destination: str
    start_date: date
    end_date: date
    origin: str = ""                 # without it the flights agent has nothing to search
    preferences: str = ""            # free text: pace, interests, budget, who's travelling
    save_to_calendar: bool = False   # opt-in; nothing is written unless asked
