# Placeholder — Dev C will implement asyncpg connection pool here
# get_db() dependency, connection pool init/teardown
import os
import asyncpg  # type: ignore
from dotenv import load_dotenv  # type: ignore

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/empathy_db")

pool = None

async def connect_db():
    global pool
    print(f"Connecting to database with asyncpg...")
    try:
        pool = await asyncpg.create_pool(dsn=DATABASE_URL)
        
        # Health check: SELECT 1
        async with pool.acquire() as conn:
            result = await conn.fetchval('SELECT 1')
            if result == 1:
                print("✅ Database connection successful. Initial health check passed (SELECT 1).")
            else:
                print("❌ Database health check failed.")
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        raise e

async def disconnect_db():
    global pool
    if pool:
        print("Disconnecting from database...")
        await pool.close()

async def get_db_pool():
    global pool
    if pool is None:
        raise Exception("Database pool is not initialized")
    return pool
