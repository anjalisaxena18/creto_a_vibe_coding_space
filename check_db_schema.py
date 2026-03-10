import asyncio
import os
import psycopg
import sys
from dotenv import load_dotenv

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

load_dotenv()

async def list_columns():
    db_url = os.getenv("DATABASE_URL")
    try:
        async with await psycopg.AsyncConnection.connect(db_url) as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'checkpoints'")
                cols = await cur.fetchall()
                print("Columns in 'checkpoints':", [c[0] for c in cols])
                
                await cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
                tables = await cur.fetchall()
                print("Tables in public schema:", [t[0] for t in tables])
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(list_columns())
