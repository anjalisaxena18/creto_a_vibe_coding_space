import os
import httpx
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from utils.llm import get_llm
from memory.project_store import project_store
from dotenv import load_dotenv

load_dotenv()
auth_scheme = HTTPBearer()

def get_llm_service():
    return get_llm()

def get_project_store():
    return project_store

async def verify_django_token(token: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    """
    Verifies the bearer token against the Django API.
    Expects DJANGO_API_URL to be the base URL of the Django service.
    """
    verify_url = os.getenv("DJANGO_SECURITY_CHECK_URL", "http://192.168.20.63:8000/api/security-check")
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                verify_url,
                headers={"Authorization": f"Bearer {token.credentials}"},
                timeout=10.0
            )
            
            if resp.status_code != 200:
                print(f"[AUTH] Token verification failed: {resp.status_code}")
                raise HTTPException(status_code=401, detail="Unauthorized: Invalid or expired token")
  
            return resp.json()
            
    except httpx.RequestError as exc:
        print(f"[AUTH] Connection error to Django: {exc}")
        raise HTTPException(status_code=503, detail="Authentication service unreachable")
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        print(f"[AUTH] Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Authentication error")
