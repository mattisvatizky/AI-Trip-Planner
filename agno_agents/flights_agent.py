import os

import serpapi
from agno.agent import Agent
from agno.tools import tool
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file


client = serpapi.Client(api_key=os.getenv("SERPAPI_API_KEY"))

MAX_FLIGHTS = 5


@tool(
    name="flights_search",
    description=(
        "Search round-trip flights. Airports as IATA codes (e.g. TLV, BCN). "
        "Dates as YYYY-MM-DD."
    ),
)
def flights_search(
    departure_id: str,
    arrival_id: str,
    outbound_date: str,
    return_date: str,
    currency: str = "EUR",
) -> dict:
    results = client.search({
        "engine": "google_flights",
        "departure_id": departure_id,
        "arrival_id": arrival_id,
        "outbound_date": outbound_date,
        "return_date": return_date,
        "currency": currency,
        "hl": "en",
    })

    def summarize(option: dict) -> dict:
        return {
            "price": option.get("price"),
            "total_duration_min": option.get("total_duration"),
            "type": option.get("type"),
            "legs": [
                {
                    "from": (leg.get("departure_airport") or {}).get("id"),
                    "to": (leg.get("arrival_airport") or {}).get("id"),
                    "depart": (leg.get("departure_airport") or {}).get("time"),
                    "arrive": (leg.get("arrival_airport") or {}).get("time"),
                    "airline": leg.get("airline"),
                    "flight_number": leg.get("flight_number"),
                    "travel_class": leg.get("travel_class"),
                }
                for leg in (option.get("flights") or [])
            ],
            "layovers": [
                (l or {}).get("name") for l in (option.get("layovers") or [])
            ],
        }

    options = (results.get("best_flights") or []) + (results.get("other_flights") or [])
    insights = results.get("price_insights") or {}

    return {
        "route": f"{departure_id} -> {arrival_id}",
        "outbound_date": outbound_date,
        "return_date": return_date,
        "currency": currency,
        "flights": [summarize(o) for o in options[:MAX_FLIGHTS]],
        # price_history is a long time series; keep only the headline numbers.
        "price_level": insights.get("price_level"),
        "lowest_price": insights.get("lowest_price"),
        "typical_price_range": insights.get("typical_price_range"),
    }


flights_agent = Agent(
    name="Flights Agent",
    role="Finds round-trip flight options and tells the traveler if the price is fair.",
    description="An agent that searches real flight options and price levels.",
    instructions=[
        "Use the flights_search tool. Airports must be IATA codes — convert city names "
        "yourself (Barcelona -> BCN, Porto -> OPO, Tel Aviv -> TLV).",
        "If the task gives no origin, say an origin is needed and do not guess one.",
        "When a city has several airports, pick the main international one and say which "
        "you used.",
        "Report at most four options: price, airline, total duration, number of stops, and "
        "departure/arrival times. Highlight the cheapest and the fastest if they differ.",
        "Always report price_level against typical_price_range, e.g. 'EUR 698 is high — this "
        "route typically runs EUR 430-610'. That comparison is the useful part.",
        "Only report flights present in the tool results. Never invent airlines, times, or "
        "fares, and never adjust a price.",
        "Say that fares are live at search time and change frequently.",
        "You research only. You cannot book, ticket or hold a fare, and you have no tool that "
        "could. Present options for the traveler to book themselves on the airline or an "
        "agency site.",
        "Never say or imply a flight is booked, ticketed or held. Never ask for payment or "
        "passport details.",
    ],
    tools=[
        flights_search
    ],
    model=OpenAIResponses(id="gpt-4o-mini"),
)
