# shared_config.py
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from logSetting import get_logger

logger = get_logger("SharedConfig")

# News Agent Configuration
NEWS_AGENT_PORT = 9000
NEWS_AGENT_ROUTE = "news/"
NEWS_AGENT_BASE_URL = f"http://localhost:{NEWS_AGENT_PORT}"

NEWS_AGENT_SKILL = AgentSkill(
    id='get_latest_news',
    name='Get Latest News',
    description='Provides the latest news headline.',
    tags=['news', 'information'],
    examples=['what is the news?', 'latest headline', 'give me news']
)
logger.info(f"Defined NEWS_AGENT_SKILL: {NEWS_AGENT_SKILL}")

NEWS_AGENT_CARD = AgentCard(
    name='News Information Agent',
    description='Provides news headlines for the TLDR of the day.',
    url=f"{NEWS_AGENT_BASE_URL}/{NEWS_AGENT_ROUTE}",
    version='1.0.0',
    defaultInputModes=['text'],
    defaultOutputModes=['text'],
    capabilities=AgentCapabilities(streaming=True),
    skills=[NEWS_AGENT_SKILL],
    supportsAuthenticatedExtendedCard=False
)
logger.info(f"Defined NEWS_AGENT_CARD: {NEWS_AGENT_CARD}")


# Events Agent Configuration
EVENTS_AGENT_PORT = 9001
EVENTS_AGENT_ROUTE = "events/"
EVENTS_AGENT_BASE_URL = f"http://localhost:{EVENTS_AGENT_PORT}"

EVENTS_AGENT_SKILL = AgentSkill(
    id='get_upcoming_events',
    name='Get Upcoming Events',
    description='Provides information about upcoming events.',
    tags=['events', 'calendar'],
    examples=['what events are coming?', 'upcoming events', 'show me events']
)

EVENTS_AGENT_CARD = AgentCard(
    name='Events Information Agent',
    description='Provides information about upcoming events.',
    url=f"{EVENTS_AGENT_BASE_URL}/{EVENTS_AGENT_ROUTE}",
    version='1.0.0',
    defaultInputModes=['text'],
    defaultOutputModes=['text'],
    capabilities=AgentCapabilities(streaming=True),
    skills=[EVENTS_AGENT_SKILL],
    supportsAuthenticatedExtendedCard=False
)

# Export all configurations
AGENT_CONFIGS = {
    'news': {
        'port': NEWS_AGENT_PORT,
        'route': NEWS_AGENT_ROUTE,
        'base_url': NEWS_AGENT_BASE_URL,
        'card': NEWS_AGENT_CARD,
        'card_dict': NEWS_AGENT_CARD.model_dump(),
        'skill': NEWS_AGENT_SKILL
    },
    'events': {
        'port': EVENTS_AGENT_PORT,
        'route': EVENTS_AGENT_ROUTE,
        'base_url': EVENTS_AGENT_BASE_URL,
        'card': EVENTS_AGENT_CARD,
        'card_dict': EVENTS_AGENT_CARD.model_dump(),
        'skill': EVENTS_AGENT_SKILL
    }
}