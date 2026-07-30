from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

from models import Itinerary

load_dotenv()  # Load environment variables from .env file


# Not a team member — the endpoint runs this after the plan is written, to turn
# the itinerary prose into typed events for the .ics download.
itinerary_extractor_agent = Agent(
    name="Itinerary Extractor",
    description="Converts a written trip plan into a structured list of calendar events.",
    instructions=[
        "You are given a finished trip plan in markdown. Extract its day-by-day itinerary "
        "as structured events. Extract only — never invent, merge or improve.",
        "One event per scheduled activity. Use the real calendar dates from the plan's day "
        "headings, and the times given for each activity.",
        "When an activity has a time but no explicit end, give it a sensible duration: "
        "90 minutes for a museum or sight, 60 for a meal, 30 for a short stop.",
        "When a day's item has no time at all, skip it. Skip anything that is not a "
        "placeable activity — packing advice, budget notes, general tips.",
        "Set location to the venue and address if the plan gives one, otherwise the venue "
        "name alone. Put any caveat from the plan (book ahead, closed Mondays) in notes.",
        "Set timezone to the IANA zone of the destination — Europe/Lisbon for Portugal, "
        "Europe/Madrid for Spain, Asia/Tokyo for Japan.",
        "Keep events in chronological order. Return no events at all rather than guessing "
        "if the plan has no dated itinerary.",
    ],
    output_schema=Itinerary,
    model=OpenAIResponses(id="gpt-4o-mini"),
)
