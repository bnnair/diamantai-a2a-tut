# Standard library imports
import asyncio # For running async client code
from logSetting import get_logger
from uuid import uuid4

# Third-party imports
import httpx
# uvicorn is mainly for command-line.
# We will instruct users to run servers in separate terminals.

# A2A SDK imports
from a2a.client import ClientFactory, ClientConfig
from a2a.client import A2ACardResolver
from a2a.utils import new_agent_parts_message
from a2a.types import (
    TransportProtocol,
    Message,
    MessageSendParams,
    SendMessageRequest,
    )

import asyncio
from logSetting import get_logger
from a2a.types import TextPart
from shared_config import AGENT_CONFIGS


logger = get_logger("MainAgent")



class MultiAgentOrchestrator:
    def __init__(self):
        self.clients = {}
        self.agent_configs = AGENT_CONFIGS  # Use shared config
        self.cards ={}
        logger.info("MultiAgentOrchestrator initialized with agent configs.")


    async def initialize_agents(self):
        """Initialize all agents using shared configuration"""
        for agent_name, config in self.agent_configs.items():
            await self._initialize_agent(agent_name, config)


    async def _initialize_agent(self, agent_name, config):
        """Initialize a single agent using shared config"""

        async with httpx.AsyncClient() as http_client:
            logger.info(f"Resolving card for {agent_name} from {config['base_url']}/{config['route']}")
            resolver = A2ACardResolver(http_client, base_url=f"{config['base_url']}/{config['route']}")
            print(f"Attempting to resolve News Agent card from: {config['base_url']}/{config['route']}")
            try:
                self.cards[agent_name] = await resolver.get_agent_card()
                
                print(f"--- {str(agent_name).capitalize()} Agent Card -----------------------")
                print(self.cards[agent_name].model_dump_json(indent=2))
            except Exception as e:
                print(f"Could not resolve News Agent card: {e}")
                print(f"Please ensure the News Agent server is running on port {config['port']}.")
 

    async def send_message_to_agent(self, agent_name, message_text):
        """Send message to a specific agent"""
        logger.info(f"Sending message to {agent_name} agent: {message_text}")
        async with httpx.AsyncClient() as http_client:
            try:
                config = ClientConfig(
                    httpx_client=http_client,
                    streaming=True,
                    
                )

                factory = ClientFactory(config)
                client = factory.create(card= self.cards[agent_name])        
                logger.info(f"client for {agent_name}: {client}")
                
                task_id = f"{agent_name}-task-{uuid4()}"
                
                message_parts = [
                TextPart(kind="text", text=message_text)
                ]
                
                message = Message(
                    kind="message",
                    role="user",
                    parts=[part.model_dump(mode="json") for part in message_parts],
                    messageId=task_id
                )
                
                # send_params = MessageSendParams(message=message)
                # request = SendMessageRequest(id=str(uuid4()), params=send_params)
                
                print(f"📤 Sending to {agent_name}: '{message_text}'")
                print(f"   Target: {self.agent_configs[agent_name]['card'].url}")
                
                responses = []
                async for response in client.send_message(message):
                    if hasattr(response, 'model_dump'):
                        response_data = response.model_dump()
                        responses.append(response_data)
                        
                        # Extract and display message content
                        if 'result' in response_data and 'message' in response_data['result']:
                            message_content = response_data['result']['message']
                            if 'parts' in message_content:
                                for part in message_content['parts']:
                                    if 'text' in part:
                                        print(f"📨 {agent_name} response: {part['text']}")
                
                return responses
                
            except Exception as e:
                print(f"❌ Error sending message to {agent_name}: {e}")
                return None


# async def send_to_news_agent():
#     async with httpx.AsyncClient() as http_client:

#         config = ClientConfig(
#             supported_transports=[TransportProtocol.jsonrpc]
#         )

#         factory = ClientFactory(config)
#         client = factory.create(card= news_agent_card)        

#         logger.info(f"client created: {client}  ")
#         task_id = f"client-task-{uuid4()}"
#         textmsg = "What's the latest news headline?"

#         print(f"Sending message to News Agent ({NEWS_AGENT_BASE_URL}{endpoint}) with task ID: {task_id}")

#         try:
#             message_parts = [
#                 TextPart(kind="text", text=textmsg)
#             ]
#             logger.info(f"Message parts: {message_parts}")
#             message1 = Message(
#                     role= "user",
#                     parts= message_parts, #[part.model_dump(mode="json") for part in message_parts],
#                     messageId= task_id,
#             )


#             # send_params = MessageSendParams(
#             #     message=message1  # Pass the Message object directly
#             # )
#             # logger.info(f"Send params: {send_params}")
#             # send_params = MessageSendParams(
#             #     message={
#             #         "role": "user",
#             #         "parts": message_parts, #[part.model_dump(mode="json") for part in message_parts],
#             #         "messageId": task_id,
#             #     }
#             # )

#             # request = SendMessageRequest(
#             #     id=str(uuid4()), params=send_params
#             # )
#             # logger.info(f"Send message request: {request}")
            
#             # Send the message and iterate over the streaming response
#             async for response in client.send_message(message1): ### only need Message object not request obj   
#                 print("--- News Agent Response ---")
#                 print(response.model_dump_json(indent=2))
#             print(response.parts[0].root.text)

#         except Exception as e:
#             print(f"Error sending message to News Agent: {e}")
#             print("Please ensure the News Agent server is running on port 9001.")

# To run the function:
# asyncio.run(send_to_news_agent())


# # Ensure your EventsInfoAgent server (port 9002) is running separately!
# async def stream_from_events_agent():
#     async with httpx.AsyncClient() as http_client:
#         a2a_client = A2AClient(http_client=http_client)

#         task_id = f"client-task-{uuid4()}"
#         message_parts = [new_text_message_content_part("Any updates on ongoing events?")]

#         print(f"Streaming from Events Agent ({EVENTS_AGENT_BASE_URL}) with task ID: {task_id}")
#         try:
#             message_count = 0
#             async for response_part in a2a_client.send(
#                 task_id=task_id,
#                 agent_url=EVENTS_AGENT_BASE_URL,
#                 message_parts=message_parts
#             ):

#                 if response_part:
#                     message_count += 1
#                     print(f"--- Events Agent Response Part {message_count} ---")
#                     print(response_part.model_dump_json(indent=2))
#                 else:
#                     print("Events Agent stream finished (received None signal).")
#             if message_count == 0:
#                  print("No messages received from Events Agent before stream finished.")
#         except Exception as e:
#             print(f"Error streaming from Events Agent: {e}")
#             print("Please ensure the Events Agent server is running on port 9002.")


    async def health_check(self):
        """Check if all agents are reachable"""
        import httpx
        
        health_status = {}
        async with httpx.AsyncClient() as client:
            for agent_name, config in self.agent_configs.items():
                try:
                    card_url = f"{config['base_url']}/{config['route']}.well-known/agent.json"
                    response = await client.get(card_url, timeout=5.0)
                    health_status[agent_name] = response.status_code == 200
                except:
                    health_status[agent_name] = False
        
        return health_status


async def main():
    print("Testing A2A ClientFactory...")

    orchestrator = MultiAgentOrchestrator()
    
    print("Initializing agents from shared configuration...")
    await orchestrator.initialize_agents()
    
    print(f"\nAvailable agents: {list(orchestrator.agent_configs.keys())}")
    
    # await orchestrator.send_message_to_agent("news", "What's the latest news?")
    
    
    # Health check
    print("\n🧪 Health check:")
    health = await orchestrator.health_check()
    for agent, healthy in health.items():
        status = "✅ Healthy" if healthy else "❌ Unhealthy"
        print(f"   {agent}: {status}")
    
    # Send messages
    if all(health.values()):
        print("\n1. Sending to News Agent:")
        await orchestrator.send_message_to_agent("news", "What's the latest news?")
        
        # print("\n2. Sending to Events Agent:")
        # await orchestrator.send_message_to_agent("events", "What events are coming up?")
        
        print("\n✅ All messages completed!")
    else:
        print("\n❌ Some agents are not healthy. Please check if servers are running.")
    
    
if __name__ == "__main__":
    asyncio.run(main())