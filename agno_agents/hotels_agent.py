import os

import serpapi
from agno.agent import Agent
from agno.tools import tool
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file


client = serpapi.Client(api_key=os.getenv("SERPAPI_API_KEY"))  # Initialize SerpApi client with API key from environment variable

MAX_HOTELS = 8


@tool(
    name="hotels_search",
    description=(
        "Search hotels for a destination and stay dates. "
        "Pass the city/area alone as `query` (no dates in it), and the dates "
        "separately as YYYY-MM-DD."
    ),
)
def hotels_search(query: str, check_in_date: str, check_out_date: str) -> dict:
    results = client.search({
        "engine": "google_hotels",
        "q": query,
        "check_in_date": check_in_date,   # required by google_hotels
        "check_out_date": check_out_date, # required by google_hotels
        "hl": "en",
        "gl": "us",
    })

    # The raw payload is ~40k tokens (images, review breakdowns, nearby places).
    # Keep only what's needed to recommend a hotel.
    hotels = []
    for p in (results.get("properties") or [])[:MAX_HOTELS]:
        hotels.append({
            "name": p.get("name"),
            "class": p.get("hotel_class"),
            "rating": p.get("overall_rating"),
            "reviews": p.get("reviews"),
            "price_per_night": (p.get("rate_per_night") or {}).get("lowest"),
            "total_price": (p.get("total_rate") or {}).get("lowest"),
            "amenities": (p.get("amenities") or [])[:6],
            "link": p.get("link"),
        })

    return {
        "destination": query,
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "hotels": hotels,
    }


hotels_search_agent = Agent(
    name="Hotels Search Agent",
    role="Finds and compares real hotel options for a destination and stay dates.",
    description="An agent that can search the web for hotels using Google Search API.",
    instructions=[
        "Use the hotels_search tool. Put only the city or area in `query` — never dates, "
        "never words like 'hotels in'. Pass the dates separately as YYYY-MM-DD.",
        "The check-out date is exclusive, so pass the trip's departure date as check_out_date.",
        "One call per area is enough. Call again only if the task asks about a genuinely "
        "different city or neighborhood.",
        "Recommend at most five options from the results, spread across price levels. For "
        "each: name, nightly price, rating with review count, and one line on who it suits.",
        "Only ever name hotels that appear in the tool results. Do not add well-known hotels "
        "from memory, and do not adjust or estimate prices.",
        "State that prices are the lowest available at search time and can change.",
        "If the tool returns no hotels, say so — do not substitute invented options.",
        "You research only. You cannot book, reserve or hold a room, and you have no tool "
        "that could. Present options with links so the traveler books themselves.",
        "Never say or imply a room is booked, reserved or held. Never ask for payment or "
        "passport details.",
    ],
    tools=[
        hotels_search
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),)
