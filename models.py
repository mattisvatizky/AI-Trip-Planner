"""Request/response schemas for the trip planner API."""

from datetime import date, datetime

from pydantic import BaseModel, Field


class TripRequest(BaseModel):
    destination: str
    start_date: date
    end_date: date
    origin: str = ""                 # without it the flights agent has nothing to search
    preferences: str = ""            # free text: pace, interests, budget, who's travelling
    save_to_calendar: bool = False   # opt-in; nothing is written unless asked


class ItineraryEvent(BaseModel):
    """One scheduled activity, in the destination's local time."""

    title: str
    start: datetime = Field(description="Local start, ISO 8601: YYYY-MM-DDTHH:MM:SS")
    end: datetime = Field(description="Local end, ISO 8601: YYYY-MM-DDTHH:MM:SS")
    location: str = ""
    notes: str = ""


class Itinerary(BaseModel):
    """Structured view of the plan, used to build the .ics download."""

    timezone: str = Field(
        default="UTC",
        description="IANA timezone of the destination, e.g. Europe/Lisbon",
    )
    events: list[ItineraryEvent] = []
