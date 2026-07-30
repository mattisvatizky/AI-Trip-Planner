import os

import serpapi
from agno.agent import Agent
from agno.tools import tool
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file


client = serpapi.Client(api_key=os.getenv("SERPAPI_API_KEY"))

MAX_PLACES = 10


@tool(
    name="places_search",
    description=(
        "Look up real places on Google Maps with addresses, coordinates, ratings and "
        "opening state. Query like 'museums in Porto Portugal'."
    ),
)
def places_search(query: str) -> dict:
    results = client.search({
        "engine": "google_maps",
        "q": query,
        "type": "search",
        "hl": "en",
    })

    places = []
    for p in (results.get("local_results") or [])[:MAX_PLACES]:
        coords = p.get("gps_coordinates") or {}
        places.append({
            "name": p.get("title"),
            "address": p.get("address"),
            "type": p.get("type"),
            "rating": p.get("rating"),
            "reviews": p.get("reviews"),
            "open_state": p.get("open_state"),
            "hours": p.get("operating_hours"),
            "lat": coords.get("latitude"),
            "lng": coords.get("longitude"),
        })

    return {"query": query, "places": places}


places_agent = Agent(
    name="Places Agent",
    role="Resolves attractions to real venues with addresses, coordinates and opening hours.",
    description="An agent that looks up places, addresses and geolocation on Google Maps.",
    instructions=[
        "Use the places_search tool to turn vague attraction names into real venues.",
        "Query the way a person searches Maps: '<what> in <city>, <country>' — for example "
        "'viewpoints in Porto, Portugal'. Include the city in every query.",
        "Group related lookups into one query rather than searching each venue separately. "
        "Never run more than four searches for one task.",
        "For every place you report, give the exact address and the coordinates. Downstream "
        "agents need the address to set calendar event locations.",
        "Include rating, review count and opening state when the tool returns them.",
        "Where it helps, note which places are close together so the itinerary can group them "
        "by area — use the coordinates to judge this, and say when you are estimating.",
        "Only report places returned by the tool. Never invent an address or coordinates.",
        "Opening state reflects the moment of the search, not the travel date. Say so, and "
        "advise verifying hours before visiting.",
    ],
    tools=[
        places_search
    ],
    model=OpenAIResponses(id="gpt-4o-mini"),
)
