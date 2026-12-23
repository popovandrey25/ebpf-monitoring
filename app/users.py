from fastapi import FastAPI

from database import find, lifespan

app = FastAPI(lifespan=lifespan)


@app.get("/users/{user_id}")
async def user(user_id: int):
    return await find(app, "SELECT id, name FROM customers WHERE id = %s", user_id)
