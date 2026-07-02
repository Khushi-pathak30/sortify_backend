from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import asyncio

from app.api.api_v1.api import api_router
from app.core.config import settings
from app.core import store

app = FastAPI(title=settings.PROJECT_NAME)

# enable CORS for frontend teams; tighten in production
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

app.include_router(api_router)


@app.on_event("startup")
async def start_event_producer():
	# start background producer
	loop = asyncio.get_event_loop()
	app.state._stop_event = asyncio.Event()
	app.state._producer_task = loop.create_task(store.event_producer(app.state._stop_event))


@app.on_event("shutdown")
async def stop_event_producer():
	if hasattr(app.state, "_stop_event"):
		app.state._stop_event.set()
	if hasattr(app.state, "_producer_task"):
		app.state._producer_task.cancel()
