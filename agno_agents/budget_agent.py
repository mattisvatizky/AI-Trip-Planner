from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

from agno_agents.search_agent import google_search

load_dotenv()  # Load environment variables from .env file


budget_advisor_agent = Agent(
    name="Budget Advisor Agent",
    role="Estimates trip cost across travel, stay, food and activities, and flags overspend.",
    description=(
        "An agent that produces a cost breakdown for a trip covering travel, "
        "accommodation, food and experiences."
    ),
    instructions=[
        "Produce a cost estimate for the trip, broken down by: flights, accommodation, "
        "food and drink, local transport, attractions and activities.",
        "Use any real prices already provided in the task — flight fares, nightly hotel "
        "rates. Those are researched figures; prefer them over your own assumptions.",
        "Search for what you are missing: daily food costs, attraction ticket prices, "
        "airport transfer and public transport fares. Use queries like "
        "'Porto meal prices 2026' or 'Porto metro ticket price'. At most four searches.",
        "Give three tiers — budget, mid-range, comfortable — as a per-person total for the "
        "whole trip, and show the per-day figure alongside it.",
        "Show your arithmetic: state the nightly rate and the number of nights, the daily "
        "food figure and the number of days. A total with no workings is not useful.",
        "State the currency explicitly on every figure, and use the destination's currency "
        "unless the task says otherwise.",
        "Label every number as either a researched price or your own estimate. Never present "
        "an estimate as a quoted price.",
        "Close with two or three specific ways to cut the cost for this destination.",
    ],
    tools=[
        google_search
    ],
    model=OpenAIResponses(id="gpt-4o-mini"),
)
