import httpx
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()
async def check_django():
    url = os.getenv("DJANGO_SECURITY_CHECK_URL")
    
    with open("auth_method_test.txt", "w", encoding="ascii") as f:
        # Test GET
        f.write(f"Testing GET {url}...\n")
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(url, timeout=5.0)
                f.write(f"  [GET] Status: {resp.status_code}\n")
        except Exception as e:
            f.write(f"  [GET] Error: {e}\n")
        
        f.write("-" * 40 + "\n")
        
        # Test POST
        f.write(f"Testing POST {url}...\n")
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, timeout=5.0)
                f.write(f"  [POST] Status: {resp.status_code}\n")
        except Exception as e:
            f.write(f"  [POST] Error: {e}\n")

if __name__ == "__main__":
    asyncio.run(check_django())
