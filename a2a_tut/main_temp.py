# mainOrchestrator.py - Updated with better error handling
import asyncio
from uuid import uuid4
from a2a.client import ClientFactory, ClientConfig
from a2a.types import TransportProtocol, MessageSendParams, SendMessageRequest
from a2a.types import Message, TextPart
import json
import httpx

from shared_config import AGENT_CONFIGS

class MultiAgentOrchestrator:
    def __init__(self):
        self.clients = {}
        self.agent_configs = AGENT_CONFIGS
        
    async def initialize_agents(self):
        """Initialize all agents using shared configuration"""
        
        for agent_name, config in self.agent_configs.items():
            success = await self._initialize_agent(agent_name, config)
            if not success:
                print(f"⚠️  Will try alternative initialization for {agent_name}")
                await self._initialize_agent_alternative(agent_name, config)
    
    async def _initialize_agent(self, agent_name, config):
        """Initialize a single agent using A2A ClientFactory"""
        try:
            client_config = ClientConfig(
                supported_transports=[TransportProtocol.jsonrpc],
            )
            
            factory = ClientFactory(client_config)
            client = factory.create(card=config['card'])
            
            self.clients[agent_name] = client
            print(f"✅ {agent_name} agent initialized with A2A ClientFactory")
            return True
            
        except Exception as e:
            print(f"❌ A2A ClientFactory failed for {agent_name}: {e}")
            return False
    
    async def _initialize_agent_alternative(self, agent_name, config):
        """Alternative initialization using direct HTTP"""
        try:
            # Test if the agent card endpoint is accessible
            async with httpx.AsyncClient() as client:
                card_url = f"{config['base_url']}{config['route']}/.well-known/agent-card"
                response = await client.get(card_url, timeout=5.0)
                
                if response.status_code == 200:
                    print(f"✅ {agent_name} agent card accessible at {card_url}")
                    # We'll use direct HTTP for communication
                    self.clients[agent_name] = {
                        'type': 'http',
                        'base_url': config['base_url'],
                        'route': config['route'],
                        'card': response.json()
                    }
                    return True
                else:
                    print(f"❌ {agent_name} agent card not accessible: {response.status_code}")
                    return False
                    
        except Exception as e:
            print(f"❌ Alternative initialization failed for {agent_name}: {e}")
            return False
    
    async def send_message_to_agent(self, agent_name, message_text):
        """Send message to a specific agent"""
        if agent_name not in self.clients:
            print(f"❌ Agent '{agent_name}' not initialized")
            return None
        
        client_info = self.clients[agent_name]
        
        # Handle A2A client
        if not isinstance(client_info, dict):
            return await self._send_via_a2a_client(agent_name, message_text, client_info)
        # Handle HTTP client
        else:
            return await self._send_via_http(agent_name, message_text, client_info)
    
    async def _send_via_a2a_client(self, agent_name, message_text, client):
        """Send message using A2A client"""
        try:
            task_id = f"{agent_name}-task-{uuid4()}"
            
            message = Message(
                role="user",
                parts=[TextPart(kind="text", text=message_text)],
                messageId=task_id
            )
            
            send_params = MessageSendParams(message=message)
            request = SendMessageRequest(id=str(uuid4()), params=send_params)
            
            print(f"📤 Sending to {agent_name} via A2A: '{message_text}'")
            
            responses = []
            async for response in client.send_message(message):
                if hasattr(response, 'model_dump'):
                    response_data = response.model_dump()
                    responses.append(response_data)
                    self._process_response(agent_name, response_data)
            
            return responses
            
        except Exception as e:
            print(f"❌ A2A client error for {agent_name}: {e}")
            return None
    
    async def _send_via_http(self, agent_name, message_text, client_info):
        """Send message using direct HTTP"""
        try:
            task_id = f"{agent_name}-task-{uuid4()}"
            endpoint = f"{client_info['base_url']}{client_info['route']}/tasks"
            
            payload = {
                "message": {
                    "role": "user",
                    "parts": [
                        {
                            "root": {
                                "kind": "text",
                                "text": message_text
                            }
                        }
                    ],
                    "messageId": task_id
                }
            }
            
            print(f"📤 Sending to {agent_name} via HTTP: '{message_text}'")
            print(f"   Endpoint: {endpoint}")
            
            async with httpx.AsyncClient() as client:
                # Try regular tasks endpoint first
                response = await client.post(
                    endpoint,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    response_data = response.json()
                    self._process_response(agent_name, response_data)
                    return [response_data]
                else:
                    print(f"❌ HTTP error: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            print(f"❌ HTTP client error for {agent_name}: {e}")
            return None
    
    def _process_response(self, agent_name, response_data):
        """Process and display response data"""
        if 'result' in response_data and 'message' in response_data['result']:
            message_content = response_data['result']['message']
            if 'parts' in message_content:
                for part in message_content['parts']:
                    if 'text' in part:
                        print(f"📨 {agent_name} response: {part['text']}")
    
    async def health_check(self):
        """Check if all agents are reachable"""
        health_status = {}
        
        for agent_name, client_info in self.clients.items():
            if not isinstance(client_info, dict):
                # A2A client - assume healthy if initialized
                health_status[agent_name] = True
            else:
                # HTTP client - check connectivity
                try:
                    async with httpx.AsyncClient() as client:
                        card_url = f"{client_info['base_url']}{client_info['route']}/.well-known/agent-card"
                        response = await client.get(card_url, timeout=5.0)
                        health_status[agent_name] = response.status_code == 200
                except:
                    health_status[agent_name] = False
        
        return health_status

async def main():
    orchestrator = MultiAgentOrchestrator()
    
    print("Initializing agents...")
    await orchestrator.initialize_agents()
    
    print(f"\nAvailable agents: {list(orchestrator.clients.keys())}")
    
    # Health check
    print("\n🧪 Health check:")
    health = await orchestrator.health_check()
    for agent, healthy in health.items():
        status = "✅ Healthy" if healthy else "❌ Unhealthy"
        print(f"   {agent}: {status}")
    
    # Send messages
    if any(health.values()):
        for agent_name in orchestrator.clients.keys():
            if health.get(agent_name, False):
                print(f"\nSending to {agent_name} Agent:")
                if agent_name == 'news':
                    await orchestrator.send_message_to_agent(agent_name, "What's the latest news?")
                elif agent_name == 'events':
                    await orchestrator.send_message_to_agent(agent_name, "What events are coming up?")
        print("\n✅ All messages completed!")
    else:
        print("\n❌ No agents are healthy. Please check if servers are running.")

if __name__ == "__main__":
    asyncio.run(main())