from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse, JSONResponse
import json
import time
from typing import Optional

from app.core import store

live_router = APIRouter(prefix="/live", tags=["live"])


@live_router.get("/stream")
async def sse_stream(request: Request):
    q = store.add_sse_subscriber()

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                ev = await q.get()
                yield f"data: {json.dumps(ev)}\n\n"
        finally:
            store.remove_sse_subscriber(q)

    return StreamingResponse(event_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})


@live_router.get("/events")
async def poll_events(since: Optional[int] = None, limit: int = 20):
    data = store.get_events(since=since, limit=limit)
    return JSONResponse({"count": len(data), "generatedAt": int(time.time() * 1000), "data": data}, headers={"Cache-Control": "no-store"})


@live_router.get("/telemetry")
async def telemetry(device: Optional[str] = None):
    t = store.get_telemetry(device)
    return JSONResponse(t, headers={"Cache-Control": "no-store"})


@live_router.get("/sensors")
async def sensors(device: Optional[str] = None):
    s = store.get_sensors(device)
    return JSONResponse(s, headers={"Cache-Control": "no-store"})


@live_router.get("/camera/{cameraId}")
async def camera_meta(cameraId: str):
    c = store.get_camera(cameraId)
    return JSONResponse(c, headers={"Cache-Control": "no-store"})


@live_router.get("/summary")
async def summary():
    s = store.get_summary()
    return JSONResponse(s, headers={"Cache-Control": "no-store"})


@live_router.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    await ws.accept()
    store.add_ws(ws)
    try:
        while True:
            # wait for messages to detect client disconnects
            await ws.receive_text()
    except WebSocketDisconnect:
        store.remove_ws(ws)
