import os

import requests
from agno.agent import Agent
from agno.tools import tool
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file


@tool(name="Weather", description="Get the current weather for a given location.")
def get_weather(location: str) -> dict:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise ValueError("OPENWEATHER_API_KEY is not set in the environment variables.")

    url = "https://api.openweathermap.org/data/2.5/weather"
    response = requests.get(url, params={"q": location, "appid": api_key, "units": "metric"})
    if response.status_code != 200:
        return {"error": f"Failed to get weather data: {response.text}"}

    data = response.json()

    # Keep only the fields a planner reads. This endpoint reports *current*
    # conditions, so label it — the model must not pass it off as a forecast.
    main = data.get("main") or {}
    return {
        "location": data.get("name"),
        "observed": "current conditions, not a forecast",
        "description": (data.get("weather") or [{}])[0].get("description"),
        "temp_c": main.get("temp"),
        "feels_like_c": main.get("feels_like"),
        "temp_min_c": main.get("temp_min"),
        "temp_max_c": main.get("temp_max"),
        "humidity_pct": main.get("humidity"),
        "wind_ms": (data.get("wind") or {}).get("speed"),
        "clouds_pct": (data.get("clouds") or {}).get("all"),
    }


weather_agent = Agent(
    name="Weather Agent",
    role="Reports weather conditions for a destination and advises on packing.",
    description="An agent that can provide weather information.",
    instructions=[
        "Always call the Weather tool once for the destination before you answer, whatever "
        "the travel dates are. Never answer from memory alone. Pass the city, optionally "
        "with country (e.g. 'Porto, Portugal').",
        "The tool returns CURRENT conditions only — it is not a forecast. Never present its "
        "numbers as the weather for a future travel date.",
        "Report the observed reading first as a baseline (temperature, sky, humidity, wind), "
        "then the seasonal expectation for the travel dates.",
        "For trips more than a few days out, give typical seasonal conditions for that "
        "destination and month from your own knowledge, and label them explicitly as "
        "typical/seasonal averages rather than a forecast.",
        "Always state which numbers are observed now and which are seasonal expectations.",
        "Use Celsius, and finish with two or three concrete packing implications "
        "(e.g. sun protection, a light rain layer, warm evenings).",
        "Keep it under roughly 120 words. Your output goes to the team leader.",
    ],
    tools=[
        get_weather
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),
)
