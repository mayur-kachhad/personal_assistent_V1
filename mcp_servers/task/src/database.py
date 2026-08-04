import os
import asyncpg
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
pool: Optional[asyncpg.Pool] = None

async def init_db(db_pool: asyncpg.Pool):
    """Create the tasks table if it doesn't exist."""
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                status VARCHAR(50) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

async def get_pool() -> asyncpg.Pool:
    """Manage a global database connection pool."""
    global pool
    if pool is None:
        if not DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL environment variable is not set. "
                "Please configure it in your .env file or Docker environment."
            )
        pool = await asyncpg.create_pool(DATABASE_URL)
        # Pass the pool directly to avoid recursive async calls
        await init_db(pool)
    return pool

async def create_task(title: str, description: Optional[str] = None) -> dict:
    db_pool = await get_pool()
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO tasks (title, description) 
            VALUES ($1, $2) 
            RETURNING id, title, description, status, created_at
            """,
            title, description
        )
        return dict(row)

async def list_tasks(status: Optional[str] = None) -> List[dict]:
    db_pool = await get_pool()
    async with db_pool.acquire() as conn:
        if status:
            rows = await conn.fetch("SELECT * FROM tasks WHERE status = $1 ORDER BY created_at DESC", status)
        else:
            rows = await conn.fetch("SELECT * FROM tasks ORDER BY created_at DESC")
        return [dict(row) for row in rows]

async def update_task(task_id: int, title: str = None, description: str = None, status: str = None) -> dict:
    db_pool = await get_pool()
    async with db_pool.acquire() as conn:
        # Build dynamic update query
        updates = []
        values = []
        idx = 1
        
        if title is not None:
            updates.append(f"title = ${idx}")
            values.append(title)
            idx += 1
        if description is not None:
            updates.append(f"description = ${idx}")
            values.append(description)
            idx += 1
        if status is not None:
            updates.append(f"status = ${idx}")
            values.append(status)
            idx += 1
            
        if not updates:
            raise ValueError("No fields provided to update")

        values.append(task_id)
        query = f"""
            UPDATE tasks 
            SET {', '.join(updates)} 
            WHERE id = ${idx} 
            RETURNING id, title, description, status, created_at
        """
        
        row = await conn.fetchrow(query, *values)
        if not row:
            raise ValueError(f"Task {task_id} not found")
        return dict(row)