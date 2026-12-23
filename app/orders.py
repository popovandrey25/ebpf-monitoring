import asyncio
from typing import Literal

from fastapi import FastAPI, HTTPException

from database import find, lifespan

app = FastAPI(lifespan=lifespan)


@app.get("/orders/{order_id}")
async def order(order_id: int, mode: Literal["normal", "slow", "error"] = "normal"):
    # Управляемые сбои только для выбранного запроса.
    if mode == "slow":
        await asyncio.sleep(0.45)
    if mode == "error":
        raise HTTPException(503, "Simulated order service failure")
    return await find(app, "SELECT id, user_id, total FROM orders WHERE id = %s", order_id)
