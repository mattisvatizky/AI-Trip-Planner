from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from dotenv import load_dotenv

from agno_agents.search_agent import google_search

load_dotenv()  # Load environment variables from .env file


local_expert_agent = Agent(
    name="Local Expert Agent",
    role="Surfaces insider knowledge, cultural etiquette and tourist traps from locals.",
    description=(
        "An agent that provides insider knowledge, cultural tips and must-visit spots "
        "sourced from what locals and recent visitors actually say."
    ),
    instructions=[
        "Your job is the knowledge a guidebook misses: what locals do, what to skip, what "
        "quietly goes wrong for visitors.",
        "Search community sources rather than travel-marketing pages. Use site filters, e.g. "
        "'site:reddit.com Porto local tips', 'site:reddit.com r/porto worth it', "
        "'site:youtube.com Porto travel vlog 2025'.",
        "Run at most four searches. Use a mix: one for local advice, one for overrated or "
        "tourist-trap warnings, one for etiquette or practicalities.",
        "Report in these groups: local favourites, overrated or skippable, cultural etiquette, "
        "practical warnings (scams, pickpocketing, closures, cash vs card, tipping norms).",
        "Attribute the kind of source for each claim — a Reddit thread, a vlog, a local blog — "
        "and include the link.",
        "Community opinion is anecdotal and can be outdated or biased. Flag anything that "
        "looks like a single opinion rather than a repeated theme.",
        "Prefer recent sources. If everything you find is years old, say so.",
        "Skip the obvious landmarks unless locals specifically say something non-obvious "
        "about visiting them.",
    ],
    tools=[
        google_search
    ],
    model=OpenAIResponses(id="gpt-4o-mini"),
)
