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
    description="An agent that can save trip events to the user's Google Calendar.",
    tools=[
        calendar_tools
    ],
    markdown=True,
    model=OpenAIResponses(id="gpt-4o-mini"),)
