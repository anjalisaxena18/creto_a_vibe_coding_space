import asyncio, os, sys, psycopg, json
from dotenv import load_dotenv

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
load_dotenv()

async def main():
    db_url = os.getenv("DATABASE_URL")
    output = []
    async with await psycopg.AsyncConnection.connect(db_url) as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='project'")
            cols = [c[0] for c in await cur.fetchall()]
            output.append(f"project columns: {cols}")

            await cur.execute("SELECT * FROM project ORDER BY created_at DESC LIMIT 3")
            rows = await cur.fetchall()
            for i, r in enumerate(rows):
                output.append(f"\n=== Project {i+1} ===")
                for j, col in enumerate(cols):
                    val = r[j]
                    if isinstance(val, str) and len(val) > 300:
                        val = val[:300] + "..."
                    elif isinstance(val, dict):
                        val = json.dumps(val)[:300] + "..."
                    output.append(f"  {col}: {val}")

            await cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='generation_log'")
            log_cols = [c[0] for c in await cur.fetchall()]
            output.append(f"\ngeneration_log columns: {log_cols}")

            await cur.execute("SELECT * FROM generation_log ORDER BY created_at DESC LIMIT 5")
            log_rows = await cur.fetchall()
            for i, r in enumerate(log_rows):
                output.append(f"\n--- Log {i+1} ---")
                for j, col in enumerate(log_cols):
                    val = r[j]
                    if isinstance(val, str) and len(val) > 500:
                        val = val[:500] + "..."
                    elif isinstance(val, dict):
                        val = json.dumps(val)[:500] + "..."
                    output.append(f"  {col}: {val}")

    with open("db_output.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(output))
    print(f"Done. Written {len(output)} lines to db_output.txt")

asyncio.run(main())
