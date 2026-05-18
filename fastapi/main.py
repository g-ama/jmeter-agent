import asyncio
import random

from fastapi import FastAPI

app = FastAPI()


@app.get("/operations")
async def operations():
    delay = random.uniform(0, 5)
    await asyncio.sleep(delay)
    return {"status": "ok", "delay": delay}
