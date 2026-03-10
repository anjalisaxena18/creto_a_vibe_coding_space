import asyncio
import os
import sys
import json
from dotenv import load_dotenv

# Fix path to include poc directory
sys.path.append(os.path.join(os.getcwd(), "poc"))

from memory.project_store import project_store

async def inspect_db():
    load_dotenv()
    
    print("Fetching History...")
    history = await project_store.get_history()
    
    print(f"Total projects in DB: {len(history)}")
    
    for project in history[:10]:
        files = project.files or {}
        print(f"ID: {project.id} | Intent: {str(project.user_intent)[:30]} | Files: {len(files)} | Updated: {project.updated_at}")
        
        if len(files) > 0:
            for path, file_data in list(files.items())[:3]:
                content = file_data.get("content", "") if isinstance(file_data, dict) else str(file_data)
                trunc = "[LARGE FILE" in content
                print(f"  - {path}: {len(content)} bytes (Truncated: {trunc})")

if __name__ == "__main__":
    asyncio.run(inspect_db())
