import asyncio
import os
import psycopg
import sys
from dotenv import load_dotenv

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

load_dotenv()

async def check_db():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("DATABASE_URL not found")
        return

    try:
        async with await psycopg.AsyncConnection.connect(db_url) as conn:
            async with conn.cursor() as cur:
                # Check projects table
                await cur.execute("SELECT id, intent, current_step, created_at FROM checkpoints ORDER BY created_at DESC LIMIT 5")
                projects = await cur.fetchall()
                
                print(f"--- Last 5 Projects ---")
                for row in projects:
                    print(f"ID: {row[0]}")
                    print(f"Intent: {row[1]}")
                    print(f"Step: {row[2]}")
                    print(f"Created: {row[3]}")
                    print("-" * 20)
                
                if projects:
                    last_id = projects[0][0]
                    # Check for errors or diagnostic reports in the state
                    await cur.execute("SELECT data FROM checkpoints WHERE id = %s ORDER BY created_at DESC LIMIT 1", (last_id,))
                    res = await cur.fetchone()
                    if res:
                        state = res[0]
                        print(f"\nLast project state details (ID: {last_id}):")
                        print(f"Current Step: {state.get('current_step')}")
                        print(f"Errors: {state.get('errors')}")
                        print(f"Diagnostic Report: {state.get('diagnostic_report')}")
                        files = state.get('files', {})
                        print(f"Files count: {len(files)}")
                        print(f"File names: {list(files.keys())}")
                        
                        # Any structural errors reported during last run?
                        if state.get('diagnostic_report'):
                             print(f"\nDIAGNOSTIC REPORT excerpt: {state.get('diagnostic_report')[:500]}...")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(check_db())
