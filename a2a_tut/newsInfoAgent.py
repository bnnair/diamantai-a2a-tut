from typing import Optional
import uvicorn
import asyncio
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

# Import shared configuration
from shared_config import NEWS_AGENT_PORT, NEWS_AGENT_ROUTE, NEWS_AGENT_BASE_URL, NEWS_AGENT_CARD


logger = get_logger("NewsInfoAgent")

# NewsInfoAgent: Provides news information
class NewsInfoAgent:
    """A simple agent that provides a static news headline."""
    async def get_latest_news(self, query: Optional[str] = None) -> str:
        # In a real agent, this would involve dynamic logic, API calls, etc.
        # The query parameter could be used to tailor the news.
        logger.info(f"NewsInfoAgent received query: {query}")
        return "Breaking News: AI discovers a new way to make coffee!"
    
    
    
# NewsInfoAgentExecutor: Implements the A2A AgentExecutor interface
class NewsInfoAgentExecutor(AgentExecutor):
    """Handles A2A requests for the NewsInfoAgent."""

    def __init__(self):
        super().__init__()
        self.agent = NewsInfoAgent()
        logger.info("NewsInfoAgentExecutor initialized.")

    async def execute(self, context: RequestContext, event_queue: EventQueue, ) -> None:

        logger.info(f"context: {context} ")
        logger.info(f"NewsInfoAgentExecutor executing task: {context.task_id}")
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
            await event_queue.enqueue_event(new_agent_text_message("Searching for the latest news..."))
            await asyncio.sleep(1)  # Simulate some work

            # Enqueue another intermediate update
            await event_queue.enqueue_event(new_agent_text_message("Processing news sources..."))
            await asyncio.sleep(1)  # Simulate more work

            # Get the final news result
            news_result = await self.agent.get_latest_news(query_text)
            
            # Enqueue the final result
            await event_queue.enqueue_event(new_agent_text_message(news_result))
            
            logger.info(f"NewsInfoAgentExecutor successfully streamed news: {news_result}")

        except Exception as e:
            error_message = f"Error in NewsInfoAgentExecutor: {str(e)}"
            logger.error(error_message, exc_info=True)
            await event_queue.enqueue_event(new_agent_text_message(f"Sorry, an error occurred: {error_message}"))
        finally:
            # Signal task completion by enqueuing a None event
            await event_queue.enqueue_event(None)

    async def cancel(self, context: RequestContext, event_queue: EventQueue ) -> None:
        logger.warning(f"NewsInfoAgentExecutor received cancel request for task: {context.task_id}, \
                       but cancel is not supported.")
        await event_queue.enqueue_event(new_agent_text_message("Cancel operation is not supported by this agent."))
        await event_queue.enqueue_event(None)  # Signal completion

logger.info("NewsInfoAgent and NewsInfoAgentExecutor classes defined.")

# Instantiate the executor, request handler, and task store
news_agent_executor = NewsInfoAgentExecutor()
news_task_store = InMemoryTaskStore()
news_request_handler = DefaultRequestHandler(
    agent_executor=news_agent_executor,
    task_store=news_task_store,
)

# Create the A2A Starlette Application for the News Agent
news_agent_server_app = A2AStarletteApplication(
    agent_card=NEWS_AGENT_CARD,
    http_handler=news_request_handler,
    # extended_agent_card can be provided if supportsAuthenticatedExtendedCard is True
).build() # .build() returns the Starlette app instance

logger.info("A2AStarletteApplication for News Agent created.{news_agent_server_app}")
# Create a simple health check endpoint
async def health_check(request):
    return JSONResponse({"status": "healthy", "service": "NewsInfoAgent"})

async def test_endpoint(request):
    """Test endpoint to check if basic HTTP works"""
    return JSONResponse({"message": "Test endpoint working", "endpoint": "/test"})


# Create the main Starlette app with mounted routes
app = Starlette(
    routes=[
        Route("/health", health_check),  # Health check endpoint
        Route("/test", test_endpoint),    # Test endpoint
        Mount("/news", app=news_agent_server_app) # Mount A2A app under /a2a path
    ]
)

logger.info(f"A2AStarletteApplication for News Agent created and built.")

print("News Agent server configuration is ready. ",
      f"It should listen on port {NEWS_AGENT_PORT} as per NEWS_AGENT_BASE_URL ({NEWS_AGENT_BASE_URL}/{NEWS_AGENT_ROUTE}).")


if __name__ == '__main__':
    logger.info(f"Starting News Agent server on {NEWS_AGENT_BASE_URL}/{NEWS_AGENT_ROUTE}")
    logger.info("Available debug endpoints: /health, /test, /debug/routes")
    uvicorn.run(app, host='0.0.0.0', port=NEWS_AGENT_PORT) # Port matches NEWS_AGENT_BASE_URL