from agno.agent import Agent
from agno.tools import tool

from agno.models.openai import OpenAIResponses

@tool(name="Weather", description="Get the current weather for a given location.")
def get_weather(location: str) -> dict:
    import requests
    import os

    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise ValueError("OPENWEATHER_API_KEY is not set in the environment variables.")

    url = f"http://api.openweathermap.org/data/2.5/weather?q={location}&appid={api_key}&units=metric"
    response = requests.get(url)
    if response.status_code != 200:
        return {"error": f"Failed to get weather data: {response.text}"}
    
    return response.json()


weather_agent = Agent(
    name="Weather Agent",
    description="An agent that can provide weather information.",
    tools=[
        get_weather
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),
)