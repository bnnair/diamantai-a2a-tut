from typing import Optional
import uvicorn
from logSetting import get_logger
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message # For agent executor's response

from a2a.server.tasks import InMemoryTaskStore # Example task store
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.apps import A2AStarletteApplication

from starlette.applications import Starlette
from starlette.routing import Mount, Route
from starlette.responses import JSONResponse

logger = get_logger("EventsInfoAgent")

from shared_config import EVENTS_AGENT_PORT, EVENTS_AGENT_ROUTE, EVENTS_AGENT_BASE_URL, EVENTS_AGENT_CARD


# EventsInfoAgent: Provides event information
class EventsInfoAgent:
    """A simple agent that provides a static event update."""
    async def get_current_events(self, query: Optional[str] = None) -> str:
        # In a real agent, this would involve dynamic logic, API calls, etc.
        logger.info(f"EventsInfoAgent received query: {query}")
        return "Current Event: The annual 'Innovate AI' conference is happening this week!"

# EventsInfoAgentExecutor: Implements the A2A AgentExecutor interface
class EventsInfoAgentExecutor(AgentExecutor):
    """Handles A2A requests for the EventsInfoAgent."""

    def __init__(self):
        super().__init__()
        self.agent = EventsInfoAgent()
        logger.info("EventsInfoAgentExecutor initialized.")

    async def execute(self, context: RequestContext, event_queue: EventQueue, ) -> None:

        logger.info(f"EventsInfoAgentExecutor executing task: {context.task_id}")
        if context._params:
            logger.info(f"Request message content: {context._params.model_dump_json(indent=2)}")

        # logger.info(f"message===: {context._params.message if context._params else 'No message'}")
        logger.info(f"message parts===: {context._params.message.parts if context._params and context._params.message else 'No message parts'}")
        logger.info("------------------------------------------------------")
        # logger.info(f"message parts detail===: {[part.model_dump(mode='json') for part in context._params.message.parts] if context._params and context._params.message and context._params.message.parts else 'No message parts detail'}")
        
        # logger.info(f"parts.root.kind===: {[part.root.kind for part in context._params.message.parts] if context._params and context._params.message and context._params.message.parts else 'No parts root kind'}")
        # logger.info(f"parts.root.text===: {[part.root.text for part in context._params.message.parts if part.root.kind == 'text'] if context._params and context._params.message and context._params.message.parts else 'No parts root text'}")
 
        query_text = None
        if context._params and context._params.message and context._params.message.parts:
            for part in context._params.message.parts:
                if part.root.kind == 'text':
                    query_text = part.root.text[0] if isinstance(part.root.text, list) else part.root.text
                    logger.info(f"Extracted query from message: {query_text}")
                    break

        try:
            event_result = await self.agent.get_current_events(query_text)
            await event_queue.enqueue_event(new_agent_text_message(event_result))
            logger.info(f"EventsInfoAgentExecutor successfully sent event info: {event_result}")
        except Exception as e:
            error_message = f"Error in EventsInfoAgentExecutor: {str(e)}"
            logger.error(error_message, exc_info=True)
            await event_queue.enqueue_event(new_agent_text_message(f"Sorry, an error occurred: {error_message}"))
        finally:
            await event_queue.enqueue_event(None) # Signal completion

    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        logger.warning(f"EventsInfoAgentExecutor received cancel request for task: {context.task_id}, but cancel is not supported.")
        await event_queue.enqueue_event(new_agent_text_message("Cancel operation is not supported by this agent."))
        await event_queue.enqueue_event(None) # Signal completion

logger.info("EventsInfoAgent and EventsInfoAgentExecutor classes defined.")

# Instantiate the executor, request handler, and task store
events_agent_executor = EventsInfoAgentExecutor()
events_task_store = InMemoryTaskStore()
events_request_handler = DefaultRequestHandler(
    agent_executor=events_agent_executor,
    task_store=events_task_store,
)

# Create the A2A Starlette Application for the Events Agent
events_agent_server_app = A2AStarletteApplication(
    agent_card=EVENTS_AGENT_CARD,
    http_handler=events_request_handler,
).build()

logger.info(f"A2AStarletteApplication for Events Agent created and built.")

# Create a simple health check endpoint
async def health_check(request):
    return JSONResponse({"status": "healthy", "service": "NewsInfoAgent"})

# Create main app with route mounting
app = Starlette(
    routes=[
        Route("/health", health_check),  # Health check endpoint
        Mount("/events", app=events_agent_server_app),  # Mount under /events
    ]
)

if __name__ == '__main__':
    logger.info(f"Starting Events Agent server on {EVENTS_AGENT_BASE_URL}{EVENTS_AGENT_ROUTE}")
    uvicorn.run(app, host='0.0.0.0', port=EVENTS_AGENT_PORT) # Port matches EVENTS_AGENT_BASE_URL