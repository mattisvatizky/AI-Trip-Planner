import os

import serpapi
from agno.agent import Agent
from agno.tools import tool
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file


client = serpapi.Client(api_key=os.getenv("SERPAPI_API_KEY"))  # Initialize SerpApi client with API key from environment variable

MAX_RESULTS = 6


@tool(name="google_search", description="Search the web using Google Search API.")
def google_search(query: str) -> dict:
    results = client.search({
        "q": query,
        "location": "United States",
        "hl": "en",
        "gl": "us",
        "google_domain": "google.com",
    })

    # Raw payload is ~17k tokens; keep the parts a planner actually reads.
    return {
        "query": query,
        "results": [
            {
                "title": r.get("title"),
                "snippet": r.get("snippet"),
                "link": r.get("link"),
            }
            for r in (results.get("organic_results") or [])[:MAX_RESULTS]
        ],
        "top_sights": [
            {
                "title": s.get("title"),
                "description": s.get("description"),
                "rating": s.get("rating"),
            }
            for s in ((results.get("top_sights") or {}).get("sights") or [])[:MAX_RESULTS]
        ],
        "answer_box": (results.get("answer_box") or {}).get("snippet"),
    }


google_search_agent = Agent(
    name="Google Search Agent",
    description="An agent that can search the web using Google Search API.",
    tools=[
        google_search
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),)
