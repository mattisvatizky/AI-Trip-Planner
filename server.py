"""Skeleton trip-planning API.

Receives a trip request from the frontend and echoes back a confirmation.
Planning logic goes here later.
"""

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from agno.agent import Agent
from agno.team import Team
from agno_agents.search_agent import google_search_agent
from agno_agents.weather_agent import weather_agent
from agno_agents.hotels_agent import hotels_search_agent
from agno_agents.calendar_agent import calendar_agent
from models import TripRequest

# Loads .env into os.environ. OpenAI/agno read OPENAI_API_KEY from there.
load_dotenv()

app = FastAPI(title="Trip Planner API")

trip_planner_team = Team(
    name="Trip Planner Team",
    description="A team of agents that can plan trips.",
    members=[
        google_search_agent,
        weather_agent,
        hotels_search_agent,
        calendar_agent
    ],
    instructions="You are a team of agents that can plan trips. You have access to the following tools: Google Search, Weather, Hotels Search, and Calendar. Use these tools to gather information about the trip destination, weather, hotels, and other relevant details. Provide a detailed trip plan based on the user's request. Only use the Calendar Agent when the user explicitly asks to save the trip to their calendar.",
    show_members_responses=True,
    markdown=True,
    stream=True,
)

def run_team_streaming(prompt: str):
    """Run the team streaming, echo progress to the console, return the final output.

    stream=True yields events instead of a result, so consume them here: print
    what the team is doing as it happens, then pull the finished run off the team.
    """
    final = None

    for event in trip_planner_team.run(prompt, stream=True, stream_events=True):
        name = getattr(event, "event", "")
        if name.endswith("ToolCallStarted"):
            tool = getattr(event, "tool", None)
            print(f"\n  → {getattr(tool, 'tool_name', '?')}({getattr(tool, 'tool_args', {})})", flush=True)
        elif name.endswith("RunContent"):
            print(getattr(event, "content", "") or "", end="", flush=True)
        elif name.endswith("RunError"):
            print(f"\n  !! {getattr(event, 'content', '')}", flush=True)
        elif name == "TeamRunCompleted":
            final = event          # carries the assembled content + member_responses

    print(flush=True)
    return final


@app.post("/api/trip")
def plan_trip(trip: TripRequest) -> dict:
    result = run_team_streaming(
        f"plan a trip to {trip.destination} from {trip.start_date} to {trip.end_date}"
    )
    return {
        "status": "ok",
        "destination": trip.destination,
        "start_date": trip.start_date,
        "end_date": trip.end_date,
        "plan": result.content,
        "members_used": [
            m.agent_name for m in (result.member_responses or []) if m.agent_name
        ],
    }




app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse("static/index.html")
