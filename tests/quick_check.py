import asyncio
import httpx
import json
import subprocess
import sys
import os

async def quick_test():
    print("Starting server...")
    env = os.environ.copy()
    env["PYTHONPATH"] = os.getcwd()
    # Use -m to run as module to ensure relative imports work if any
    proc = subprocess.Popen(
        [sys.executable, "run_server_v3.py"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    try:
        await asyncio.sleep(15) # Wait for startup
        async with httpx.AsyncClient(timeout=30.0) as client:
            print("Sending 'hi' to /api/v1/action/...")
            try:
                # Use ndjson streaming
                async with client.stream("POST", "http://localhost:8000/api/v1/action/", json={"query": "hi"}) as response:
                    print(f"Status: {response.status_code}")
                    async for line in response.aiter_lines():
                        if line:
                            data = json.loads(line)
                            print(f"  Got event: {data.get('type')} - {data.get('content') or data.get('response')}")
                            if data.get('type') in ['chat', 'result']:
                                break
                print("Test SUCCESS")
            except Exception as e:
                print(f"Test FAILED: {e}")
                print("Server Logs:")
                # Read whatever is in the pipe
                out, _ = proc.communicate(timeout=1)
                print(out)
    finally:
        proc.terminate()

if __name__ == "__main__":
    asyncio.run(quick_test())
