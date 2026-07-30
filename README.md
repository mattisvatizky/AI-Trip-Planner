# AI Trip Planner

A multi-agent trip planner. You give it a destination, dates, optionally where
you're flying from and what you care about; a team of [agno](https://github.com/agno-agi/agno)
agents researches the trip with live APIs and returns a day-by-day plan you can
download as a calendar file or push straight to Google Calendar.

Built as the final project for *AI for Developers*.

![stack](https://img.shields.io/badge/python-3.14-blue) ![stack](https://img.shields.io/badge/agno-2.8-green) ![stack](https://img.shields.io/badge/fastapi-informational)

---

## What it actually does

A single web form posts to `POST /api/trip`. The endpoint builds a prompt and
hands it to an agno `Team` whose leader delegates to nine specialist agents in
three waves, then writes the final plan from what they report back.

```
                        ┌─────────────────────┐
   browser ──POST──────▶│  Trip Planner Team  │  (leader: delegates, assembles)
                        └──────────┬──────────┘
                                   │
   wave 1 (research, in parallel)  │
     ├─ Google Search Agent ───────┤  attractions, neighborhoods, transport
     ├─ Local Expert Agent ────────┤  Reddit / vlog insider tips
     ├─ Weather Agent ─────────────┤  current conditions + seasonal norms
     ├─ Places Agent ──────────────┤  real addresses, coordinates, hours
     ├─ Hotels Search Agent ───────┤  live nightly rates
     └─ Flights Agent ─────────────┤  live fares + price level (needs origin)
                                   │
   wave 2 (consume wave 1)         │
     ├─ Budget Advisor Agent ──────┤  tiered cost breakdown
     └─ Itinerary Planner Agent ───┤  day-by-day schedule from preferences
                                   │
   wave 3 (only if asked)          │
     └─ Calendar Agent ────────────┘  writes events to Google Calendar
                                   │
                        Itinerary Extractor  ──▶ .ics download
```

Members can't see the user's original request or each other's replies, so the
leader writes each delegated task self-contained, pasting in whatever findings
that member needs.

## Features

- **Live data, not recalled data.** Flights, hotels, and places come from
  SerpAPI (`google_flights`, `google_hotels`, `google_maps`); weather from
  OpenWeatherMap. Fares are reported against Google's own typical price range,
  so "EUR 952" arrives with "this route usually runs EUR 570–900".
- **Preferences shape the plan.** Free-text preferences ("relaxed pace, food
  markets, not into nightlife") are passed verbatim to the itinerary planner
  and honoured throughout — including dropping suggestions that conflict.
- **Calendar export two ways.** Download a standards-compliant `.ics`, or opt
  in to writing timed events directly to your Google Calendar.
- **Visible reasoning.** Every delegation and tool call is streamed to the
  server console as it happens, so you can see which agent asked what.
- **It never books anything.** See [Safety](#safety).

## Setup

Requires Python 3.10+ for the `X | None` annotation syntax (developed on 3.14).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`:

| Variable | Needed for | Where |
|---|---|---|
| `OPENAI_API_KEY` | every agent | [platform.openai.com](https://platform.openai.com/api-keys) |
| `SERPAPI_API_KEY` | search, flights, hotels, places | [serpapi.com](https://serpapi.com/manage-api-key) |
| `OPENWEATHER_API_KEY` | weather | [openweathermap.org](https://openweathermap.org/api) |

The app runs without a Google account — you just don't get the Calendar Agent.
The `.ics` download works regardless.

### Optional: Google Calendar

1. In [Google Cloud console](https://console.cloud.google.com), create a project
   and enable the **Google Calendar API**.
2. Configure the **OAuth consent screen** (External), and add your own Google
   account under **Test users**.
3. Create an **OAuth client ID** of type **Desktop app**, download the JSON, and
   save it as `credentials.json` in the project root.
4. The first calendar call opens a browser for consent and caches `token.json`.

Both files are gitignored. While the app is unverified and in "Testing", Google
expires refresh tokens after 7 days — delete `token.json` and re-consent when
calendar calls start failing.

## Running

```bash
.venv/bin/uvicorn server:app --reload --port 8000
```

Open <http://localhost:8000>. Watch the terminal for the agent stream:

```
  → delegate_task_to_member({'member_id': 'places-agent', 'task': '...'})
  → places_search({'query': 'viewpoints in Porto, Portugal'})
  → flights_search({'departure_id': 'TLV', 'arrival_id': 'OPO', ...})
  → itinerary export: 12 events
```

A full run takes **2–3 minutes** and roughly 15 tool calls. That's normal — the
browser shows a spinner throughout.

## API

`POST /api/trip`

```json
{
  "destination": "Porto, Portugal",
  "start_date": "2026-08-20",
  "end_date": "2026-08-23",
  "origin": "Tel Aviv",
  "preferences": "Two of us, relaxed pace, food markets and architecture",
  "save_to_calendar": false
}
```

Only `destination`, `start_date` and `end_date` are required. Omitting `origin`
skips the Flights Agent (it is told never to guess an origin). `save_to_calendar`
defaults to `false` and nothing is written to your calendar unless it is `true`.

Returns the markdown `plan`, the `members_used`, and an `ics` string with
`ics_event_count`.

## Project layout

```
server.py                 FastAPI app, the Team, prompt building, .ics rendering
models.py                 pydantic schemas (request + extracted itinerary)
static/index.html         single-page frontend, self-contained
agno_agents/
  search_agent.py         google_search tool  (SerpAPI)
  local_expert_agent.py   reuses google_search, targets Reddit and vlogs
  weather_agent.py        Weather tool        (OpenWeatherMap)
  places_agent.py         places_search tool  (SerpAPI google_maps)
  flights_agent.py        flights_search tool (SerpAPI google_flights)
  hotels_agent.py         hotels_search tool  (SerpAPI google_hotels)
  budget_agent.py         reuses google_search, no tool of its own
  itinerary_agent.py      no tools — pure reasoning over wave-1 findings
  calendar_agent.py       GoogleCalendarTools, create_event only
  itinerary_extractor.py  plan markdown → typed events for the .ics
```

### Two implementation notes

**Raw API responses are never handed to a model.** One `google_hotels` response
is ~165 KB (~41k tokens) and two of them exhausted the context window. Every
tool projects the payload down to the fields a planner actually reads — hotels
41k → ~700 tokens, flights 20.5k → 2.8k chars.

**The `.ics` is rendered in Python, not by a model.** iCalendar is too picky to
generate as prose: CRLF line endings, `,;\` escaped per RFC 5545, content lines
folded at 75 octets. Local times are converted to UTC with `zoneinfo`, since a
bare `TZID` is invalid without a `VTIMEZONE` block and clients disagree on how
to read one.

## Safety

The team researches and recommends. It cannot book, reserve, or pay for
anything — of its six tools, five are read-only searches and the sixth inserts
an event into your own calendar. There is no payment tool, no browser
automation, and no form submission anywhere in the code. The prompts also forbid
claiming that anything has been booked and forbid asking for card or passport
details, and every plan states plainly that nothing is reserved.

If you later add a browser/scraping tool, that changes: a browser can submit
forms. Keep such a tool read-only.

## Known limitations

- **Activity times are invented.** The itinerary planner has no knowledge of
  real opening hours or how long you'll linger. Verify before relying on them.
- **Weather is current conditions, not a forecast.** OpenWeatherMap's free
  endpoint returns today's weather; for a trip weeks out the useful content is
  the model's seasonal knowledge, which the output labels as such.
- **Prices move.** Fares and rates are live at search time only.
- **No memory.** No session storage, so each request is cold — you can't ask a
  follow-up like "make day 2 cheaper".
- **Single destination.** Multi-city comparison isn't implemented.
- **Model is hardcoded** to `gpt-4o-mini` per agent file; there's no config
  switch for GPT-4 or a local Ollama model yet.

## License

Coursework project, no license granted.
