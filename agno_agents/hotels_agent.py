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
    description="An agent that can search the web for hotels using Google Search API.",
    tools=[
        hotels_search
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),)
