from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
import json
import time
from typing import Optional

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import store
from app.db.session import get_session
from app.models.live import Device, Event, CameraFeed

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
async def poll_events(since: Optional[int] = None, limit: int = 20, session: AsyncSession = Depends(get_session)):
    stmt = select(Event).order_by(desc(Event.timestamp)).limit(limit)
    if since:
        stmt = stmt.filter(Event.timestamp > since)
    result = await session.execute(stmt)
    events = result.scalars().all()
    data = [
        {
            "id": e.event_id,
            "timestamp": e.timestamp,
            "device": e.device.device_id,
            "bin": e.bin,
            "area": e.area,
            "waste": e.waste,
            "confidence": e.confidence,
            "weightKg": e.weight_kg,
            "inferenceMs": e.inference_ms,
            "frameId": e.frame_id,
        }
        for e in events
    ]
    return JSONResponse({"count": len(data), "generatedAt": int(time.time() * 1000), "data": data}, headers={"Cache-Control": "no-store"})


@live_router.get("/telemetry")
async def telemetry(device: Optional[str] = None, session: AsyncSession = Depends(get_session)):
    stmt = select(Device)
    if device:
        stmt = stmt.filter(Device.device_id == device)
    result = await session.execute(stmt.limit(1))
    d = result.scalars().first()
    if not d:
        raise HTTPException(status_code=404, detail="Device not found")
    return JSONResponse(
        {
            "device": d.device_id,
            "timestamp": d.timestamp,
            "distanceCm": d.distance_cm,
            "metalDetected": d.metal_detected,
            "irActive": d.ir_active,
            "servoAngle": d.servo_angle,
            "wifiDbm": d.wifi_dbm,
            "cloudConnected": d.cloud_connected,
            "objectsInFrame": d.objects_in_frame,
            "avgProcessingMs": d.avg_processing_ms,
        },
        headers={"Cache-Control": "no-store"},
    )


@live_router.get("/sensors")
async def sensors(device: Optional[str] = None, session: AsyncSession = Depends(get_session)):
    stmt = select(Device).options(selectinload(Device.components))
    if device:
        stmt = stmt.filter(Device.device_id == device)
    result = await session.execute(stmt.limit(1))
    d = result.scalars().first()
    if not d:
        raise HTTPException(status_code=404, detail="Device not found")
    return JSONResponse(
        {
            "device": d.device_id,
            "timestamp": d.timestamp,
            "components": [
                {
                    "name": c.name,
                    "type": c.type,
                    "online": c.online,
                    "detail": c.detail,
                    "value": c.value,
                }
                for c in d.components
            ],
        },
        headers={"Cache-Control": "no-store"},
    )


@live_router.get("/camera/{cameraId}")
async def camera_meta(cameraId: str, session: AsyncSession = Depends(get_session)):
    stmt = select(CameraFeed).filter(CameraFeed.camera_id == cameraId)
    result = await session.execute(stmt.limit(1))
    feed = result.scalars().first()
    if not feed:
        raise HTTPException(status_code=404, detail="Camera not found")
    return JSONResponse(
        {
            "cameraId": feed.camera_id,
            "resolution": feed.resolution,
            "fps": feed.fps,
            "latencyMs": feed.latency_ms,
            "frameId": feed.frame_id,
            "timestamp": feed.timestamp,
            "streamUrl": feed.stream_url,
            "model": feed.model,
            "detections": feed.detections,
        },
        headers={"Cache-Control": "no-store"},
    )


@live_router.get("/summary")
async def summary(session: AsyncSession = Depends(get_session)):
    latest_events_stmt = select(Event).order_by(desc(Event.timestamp)).limit(1)
    count_stmt = select(Event).filter(Event.timestamp >= int(time.time() * 1000) - 60_000)
    devices_stmt = select(Device)

    latest_event = (await session.execute(latest_events_stmt)).scalars().first()
    connected_devices = (await session.execute(devices_stmt)).scalars().all()
    recent_count = len((await session.execute(count_stmt)).scalars().all())

    return JSONResponse(
        {
            "streaming": True,
            "connectedDevices": len(connected_devices),
            "eventsPerMinute": recent_count,
            "lastPrediction": {
                "waste": latest_event.waste,
                "confidence": latest_event.confidence,
                "inferenceMs": latest_event.inference_ms,
                "frameId": latest_event.frame_id,
            },
            "avgProcessingMs": int(sum(e.inference_ms for e in (await session.execute(select(Event).order_by(desc(Event.timestamp)).limit(100))).scalars().all()) / 100),
            "modelVersion": "sortify-v2.3",
        },
        headers={"Cache-Control": "no-store"},
    )


@live_router.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    await ws.accept()
    store.add_ws(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        store.remove_ws(ws)
