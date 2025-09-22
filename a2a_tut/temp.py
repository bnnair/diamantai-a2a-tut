import json
import asyncio
import httpx

async def debug_server_endpoints():
    servers = {
        'news': 'http://localhost:9000',

    }
    
    async with httpx.AsyncClient() as client:
        for server_name, base_url in servers.items():
            print(f"\n🔍 Debugging {server_name} server at {base_url}")
            
            # Test basic connectivity
            try:
                response = await client.get(f"{base_url}/health", timeout=5.0)
                print(f"✅ /health: {response.status_code} - {response.json()}")
            except Exception as e:
                print(f"❌ /health: Error - {e}")
            
            # Test debug endpoints
            endpoints = ['/test', '/debug/routes', '/.well-known/agent-card']
            for endpoint in endpoints:
                try:
                    response = await client.get(f"{base_url}{endpoint}", timeout=5.0)
                    print(f"   {endpoint}: {response.status_code}")
                    if response.status_code == 200 and endpoint == '/debug/routes':
                        print(f"      Routes: {json.dumps(response.json(), indent=2)}")
                except Exception as e:
                    print(f"   {endpoint}: Error - {e}")
            
            # Test A2A endpoints with POST
            a2a_endpoints = ['/news/tasks', '/news/tasks/stream', '/events/tasks', '/events/tasks/stream']
            for endpoint in a2a_endpoints:
                try:
                    response = await client.post(
                        f"{base_url}{endpoint}",
                        json={"test": "message"},
                        timeout=5.0
                    )
                    print(f"   POST {endpoint}: {response.status_code}")
                    if response.status_code not in [200, 404, 405]:
                        print(f"      Response: {response.text[:100]}...")
                except Exception as e:
                    print(f"   POST {endpoint}: Error - {e}")

asyncio.run(debug_server_endpoints())