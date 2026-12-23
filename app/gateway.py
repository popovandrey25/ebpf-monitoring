from contextlib import asynccontextmanager
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException

app_limits = httpx.Limits(max_keepalive_connections=0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Отдельные TCP-соединения позволяют Service распределять запросы по репликам.
    async with httpx.AsyncClient(limits=app_limits, timeout=3, trust_env=False) as client:
        app.state.client = client
        yield


app = FastAPI(lifespan=lifespan)


async def fetch(url: str):
    try:
        response = await app.state.client.get(url)
    except httpx.RequestError as exc:
        raise HTTPException(502, "Upstream unavailable") from exc
    if response.is_error:
        raise HTTPException(response.status_code, "Upstream request failed")
    return response.json()


@app.get("/checkout/{order_id}")
async def checkout(order_id: int, mode: Literal["normal", "slow", "error"] = "normal"):
    order = await fetch(f"http://orders:8000/orders/{order_id}?mode={mode}")
    user = await fetch(f"http://users:8000/users/{order['user_id']}")
    return {"order": order, "customer": user}
