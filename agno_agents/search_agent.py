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
    role="Researches destinations on the web: attractions, neighborhoods, transport, events.",
    description="An agent that can search the web using Google Search API.",
    instructions=[
        "Answer the delegated task using the google_search tool.",
        "Plan your queries before searching. One broad query usually covers a task; "
        "use a second or third only for genuinely separate topics. Never run more than "
        "four searches for a single task, and never repeat a query you already ran.",
        "Write queries as a person would type them — keywords, no full sentences.",
        "Report only what the results actually say. If the results don't cover part of "
        "the task, say so plainly instead of filling the gap from memory.",
        "Include the source link for any specific claim: a price, an opening time, a date.",
        "Return compact findings grouped by topic, not a narrative essay. Your output goes "
        "to the team leader, who writes the final plan.",
    ],
    tools=[
        google_search
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),)
