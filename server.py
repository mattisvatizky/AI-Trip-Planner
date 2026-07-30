"""Skeleton trip-planning API.

Receives a trip request from the frontend and echoes back a confirmation.
Planning logic goes here later.
"""

from datetime import datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from agno.agent import Agent
from agno.team import Team
from agno_agents.search_agent import google_search_agent
from agno_agents.weather_agent import weather_agent
from agno_agents.hotels_agent import hotels_search_agent
from agno_agents.flights_agent import flights_agent
from agno_agents.places_agent import places_agent
from agno_agents.local_expert_agent import local_expert_agent
from agno_agents.budget_agent import budget_advisor_agent
from agno_agents.itinerary_agent import itinerary_planner_agent
from agno_agents.calendar_agent import calendar_agent
from agno_agents.itinerary_extractor import itinerary_extractor_agent
from models import Itinerary, TripRequest

# Loads .env into os.environ. OpenAI/agno read OPENAI_API_KEY from there.
load_dotenv()

app = FastAPI(title="Trip Planner API")

trip_planner_team = Team(
    name="Trip Planner Team",
    description="A team of agents that can plan trips.",
    members=[
        google_search_agent,
        local_expert_agent,
        weather_agent,
        places_agent,
        flights_agent,
        hotels_search_agent,
        budget_advisor_agent,
        itinerary_planner_agent,
        calendar_agent
    ],
    instructions=[
        "You lead a trip-planning team. You have no tools of your own — you work by "
        "delegating to your members and assembling the final plan from what they return.",
        "Your members: Google Search Agent (attractions, neighborhoods, transport, events), "
        "Local Expert Agent (insider tips and tourist traps from Reddit and vlogs), "
        "Weather Agent (conditions and packing), Places Agent (real addresses, coordinates, "
        "opening hours), Flights Agent (round-trip fares and price level), Hotels Search "
        "Agent (real hotels for the dates), Budget Advisor Agent (cost breakdown), Itinerary "
        "Planner Agent (day-by-day schedule), Calendar Agent (writes to Google Calendar).",
        "Work in three waves. Wave 1, in one pass: Google Search, Local Expert, Weather, "
        "Places, Hotels, and Flights only if the request names an origin city.",
        "Wave 2: give the Budget Advisor the real fares and nightly rates from wave 1, then "
        "give the Itinerary Planner everything from wave 1 — attractions with addresses, "
        "weather, local tips, hotel area — plus any stated preferences.",
        "Wave 3: the Calendar Agent, only if the request explicitly asks to save the trip.",
        "Every delegated task must be self-contained: members cannot see the user's request "
        "or each other's replies. Always state the destination and the exact trip dates, and "
        "paste in whatever findings that member needs.",
        "This team researches and recommends only. It never books, reserves, holds, buys or "
        "pays for anything, and it has no tool that could. Present options for the traveler "
        "to book themselves.",
        "Never state or imply that a flight, hotel, tour, table or ticket has been booked, "
        "reserved or held. Do not say 'I've booked', 'reserved for you', or 'your "
        "reservation'. Say 'option', 'available at time of search', 'you can book here'.",
        "Never ask the user for card, passport or payment details, and never tell them to "
        "send such details anywhere.",
        "In the final plan, state plainly that nothing has been booked and that the traveler "
        "must make all reservations themselves.",
        "Never write to the calendar unless explicitly asked. When you do, pass through the "
        "exact dates, times, titles, timezone and event cap from the request unchanged. A "
        "calendar entry is a personal reminder, not a reservation — never describe it as one.",
        "Build the plan only from what members reported. Do not invent hotels, fares, "
        "addresses or opening hours, and never present current weather as a forecast.",
        "Keep the distinction members make between researched prices and estimates.",
        "If a member fails or returns nothing useful, say so in the plan instead of papering "
        "over the gap.",
        "Final plan in markdown for a traveler: short intro, then Weather & packing, Getting "
        "there, Where to stay, Local tips, Day-by-day itinerary with the real dates as "
        "headings, and Budget. Keep the links members provided.",
    ],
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


MAX_CALENDAR_EVENTS = 25


def build_prompt(trip: TripRequest) -> str:
    prompt = f"plan a trip to {trip.destination} from {trip.start_date} to {trip.end_date}"

    if trip.origin.strip():
        prompt += (
            f"\n\nThe traveler departs from {trip.origin.strip()} and returns there. "
            f"Have the Flights Agent search round-trip flights for these dates, and include "
            f"the fares in the budget."
        )

    if trip.preferences.strip():
        prompt += (
            f"\n\nTraveler preferences, in their own words:\n\"{trip.preferences.strip()}\"\n"
            f"Pass these verbatim to the Itinerary Planner and honour them throughout — pace, "
            f"interests, budget level and who is travelling. Where a preference rules an "
            f"otherwise good suggestion out, drop the suggestion."
        )

    # The team only touches the calendar when the request says so. Enumerate the
    # days and pin the timezone, so the model schedules against real dates in the
    # destination's local time instead of inventing them (or defaulting to UTC).
    if trip.save_to_calendar:
        days = [
            (trip.start_date + timedelta(days=i)).isoformat()
            for i in range((trip.end_date - trip.start_date).days + 1)
        ]
        prompt += (
            f"\n\nThen put this itinerary on the user's Google Calendar. Create one "
            f"separate timed event per activity by calling create_event once per activity.\n"
            f"- Trip days: {', '.join(days)}\n"
            f"- Use the IANA timezone of {trip.destination} (e.g. Europe/Madrid for Spain) "
            f"as the `timezone` argument on every event, NOT UTC.\n"
            f"- start_date and end_date must be ISO datetimes on one of the trip days, "
            f"e.g. '{days[0]}T09:30:00'. Give each activity a realistic duration.\n"
            f"- Title the activity itself, e.g. 'Sagrada Familia' — do not prefix with the city.\n"
            f"- Set `location` to the specific venue and address, not just the city.\n"
            f"- Schedule only real, placeable activities: sights, tours, notable meals, "
            f"transfers. Skip vague filler like 'explore' or 'rest'.\n"
            f"- Do not create more than {MAX_CALENDAR_EVENTS} events in total, and do not "
            f"overlap two events in time.\n"
            f"- Report how many events you created, and list them with their times, in your "
            f"final answer."
        )

    return prompt


def ics_escape(text: str) -> str:
    """Escape a value for iCalendar (RFC 5545 section 3.3.11)."""
    return (
        (text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def fold(line: str) -> str:
    """Wrap a content line at 75 octets, continuations prefixed with a space."""
    out, current = [], line
    while len(current.encode()) > 75:
        cut = 75
        while len(current[:cut].encode()) > 75:
            cut -= 1
        out.append(current[:cut])
        current = " " + current[cut:]
    out.append(current)
    return "\r\n".join(out)


def build_ics(itinerary: Itinerary, trip: TripRequest) -> str:
    """Render events as an iCalendar file, times converted to UTC.

    UTC avoids shipping a VTIMEZONE block: a bare TZID is not valid on its own
    and clients disagree on how to read it.
    """
    try:
        tz = ZoneInfo(itinerary.timezone or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        tz = ZoneInfo("UTC")

    stamp = datetime.now(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def as_utc(value: datetime) -> str:
        aware = value.replace(tzinfo=tz) if value.tzinfo is None else value
        return aware.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//AI Trip Planner//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{ics_escape(f'Trip to {trip.destination}')}",
    ]

    for index, event in enumerate(itinerary.events, start=1):
        lines += [
            "BEGIN:VEVENT",
            f"UID:{trip.start_date}-{index}-trip-planner@localhost",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{as_utc(event.start)}",
            f"DTEND:{as_utc(event.end)}",
            fold(f"SUMMARY:{ics_escape(event.title)}"),
        ]
        if event.location:
            lines.append(fold(f"LOCATION:{ics_escape(event.location)}"))
        if event.notes:
            lines.append(fold(f"DESCRIPTION:{ics_escape(event.notes)}"))
        lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def extract_itinerary(plan: str, trip: TripRequest) -> Itinerary | None:
    """Turn the finished plan into typed events. Never fail the request over this."""
    try:
        result = itinerary_extractor_agent.run(
            f"Destination: {trip.destination}\n"
            f"Trip dates: {trip.start_date} to {trip.end_date}\n\n"
            f"Plan:\n{plan}",
            stream=False,
        )
        return result.content if isinstance(result.content, Itinerary) else None
    except Exception as exc:                      # noqa: BLE001 - export is optional
        print(f"\n  !! itinerary extraction failed: {exc}", flush=True)
        return None


@app.post("/api/trip")
def plan_trip(trip: TripRequest) -> dict:
    result = run_team_streaming(build_prompt(trip))

    # Build the .ics inline so the client needs no second round trip and the
    # server keeps no per-request state.
    itinerary = extract_itinerary(result.content, trip)
    events = itinerary.events if itinerary else []
    print(f"  → itinerary export: {len(events)} events", flush=True)

    return {
        "status": "ok",
        "destination": trip.destination,
        "start_date": trip.start_date,
        "end_date": trip.end_date,
        "plan": result.content,
        "members_used": [
            m.agent_name for m in (result.member_responses or []) if m.agent_name
        ],
        "ics": build_ics(itinerary, trip) if events else None,
        "ics_event_count": len(events),
    }




app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse("static/index.html")
