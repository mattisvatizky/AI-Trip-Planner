import os

from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from agno.tools.google.calendar import GoogleCalendarTools
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

# First call opens a browser for consent, then caches the token on disk.
calendar_tools = GoogleCalendarTools(
    credentials_path=os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json"),
    token_path=os.getenv("GOOGLE_TOKEN_FILE", "token.json"),
    # GoogleCalendarTools hard-requires this exact scope for any write tool, so
    # the narrower calendar.events scope isn't an option here.
    scopes=["https://www.googleapis.com/auth/calendar"],
    # Writing new events is all this agent needs — everything else stays off so
    # the model can't read, edit, or delete the user's existing calendar.
    create_event=True,
    list_events=False,
    get_event=False,
    fetch_all_events=False,
    search_events=False,
    list_calendars=False,
    check_availability=False,
    find_available_slots=False,
    get_event_attendees=False,
    update_event=False,
    delete_event=False,
    quick_add_event=False,
    move_event=False,
    respond_to_event=False,
)

calendar_agent = Agent(
    name="Calendar Agent",
    role="Writes trip events to the user's Google Calendar when explicitly asked.",
    description="An agent that can save trip events to the user's Google Calendar.",
    instructions=[
        "Only create events the delegated task explicitly asks for. This writes to the "
        "user's real calendar, so never add events on your own initiative.",
        "Call create_event once per event. Use the exact dates and times given in the task; "
        "do not shift, round, or reinterpret them.",
        "Always pass the `timezone` argument as an IANA name for the destination "
        "(e.g. 'Europe/Madrid' for Barcelona, 'Asia/Tokyo' for Kyoto). Never leave it as "
        "UTC — the user's calendar is in a different zone and events would land hours off.",
        "start_date and end_date must be full ISO datetimes: YYYY-MM-DDTHH:MM:SS.",
        "Give every event a specific `location` — venue and address where known, not just "
        "the city name.",
        "Do not schedule two events that overlap in time, and respect any cap on the number "
        "of events stated in the task.",
        "If a create_event call fails, report the error and which event failed. Do not retry "
        "the same call repeatedly, and do not claim an event was created when it was not.",
        "The events you create are personal reminders on the user's own calendar. They book "
        "nothing. Never describe an event as a reservation, ticket or confirmed booking.",
        "Finish by listing every event you created — title, date, time — with its link.",
    ],
    tools=[
        calendar_tools
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),)
