import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncConnectionPool(
        os.environ["DATABASE_URL"], min_size=1, max_size=5,
        kwargs={"autocommit": True, "row_factory": dict_row},
    ) as pool:
        await pool.wait()
        app.state.pool = pool
        yield


async def find(app: FastAPI, sql: str, key: int):
    async with app.state.pool.connection() as conn:
        result = await conn.execute(sql, (key,))
        row = await result.fetchone()
    if row is None:
        raise HTTPException(404, "Record not found")
    return row
