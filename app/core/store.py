"""In-memory store and event producer for live APIs.

This is a temporary in-memory implementation and a seed data producer.
Replace with a real database / message broker when wiring to production.
"""
import asyncio
import random
import time
import json
from collections import deque
from typing import Dict, Any, List

from fastapi import WebSocket

# Store
devices: Dict[str, Dict[str, Any]] = {}
events: deque = deque(maxlen=2000)

# SSE subscribers: list of asyncio.Queue
sse_subscribers: List[asyncio.Queue] = []

# WebSocket connections
ws_connections: List[WebSocket] = []


def now_ms() -> int:
    return int(time.time() * 1000)


def init_sample_devices():
    # create a few sample devices
    for i in range(1, 6):
        dev_id = f"ESP32-{100+i:03d}"
        devices[dev_id] = {
            "device": dev_id,
            "timestamp": now_ms(),
            "distanceCm": random.randint(5, 60),
            "metalDetected": random.choice([False, False, True]),
            "irActive": random.choice([True, True, False]),
            "servoAngle": random.choice([0, 45, 90, 135, 180]),
            "wifiDbm": random.randint(-80, -40),
            "cloudConnected": random.choice([True, True, False]),
            "objectsInFrame": random.randint(0, 4),
            "avgProcessingMs": random.randint(30, 150),
            "components": [
                {"name": "ESP32", "type": "mcu", "online": True, "detail": "240 MHz", "value": None},
                {"name": "Camera", "type": "camera", "online": True, "detail": "OV5640 1080p", "value": "30 fps"},
                {"name": "IR Sensor", "type": "ir", "online": True, "detail": "TCRT5000", "value": "active"},
                {"name": "Metal Sensor", "type": "metal", "online": True, "detail": "LDC1000", "value": "none"},
                {"name": "Servo Motor", "type": "servo", "online": True, "detail": "MG996R 180°", "value": "90°"},
                {"name": "Wi-Fi", "type": "wifi", "online": True, "detail": "-52 dBm", "value": -52},
                {"name": "Cloud", "type": "cloud", "online": False, "detail": "Reconnecting", "value": None}
            ],
            "cameraId": f"CAM-{i:02d}",
        }


def create_event(device_id: str) -> Dict[str, Any]:
    ts = now_ms()
    eid = f"EVT-{ts}-{random.randint(1,999)}"
    waste_types = ["Plastic", "Paper", "Metal", "Organic", "Glass", "E-Waste", "Cardboard"]
    waste = random.choice(waste_types)
    event = {
        "id": eid,
        "timestamp": ts,
        "device": device_id,
        "bin": f"BIN-{random.randint(1,9999):04d}",
        "area": random.choice(["Sector A - General", "Sector B - Recycling", "Sector C - Organic"]),
        "waste": waste,
        "confidence": round(random.uniform(0.7, 0.99), 3),
        "weightKg": round(random.uniform(0.05, 2.5), 3),
        "inferenceMs": random.randint(20, 200),
        "frameId": random.randint(10000, 99999),
    }
    events.appendleft(event)
    # update device camera/frame info
    if device_id in devices:
        devices[device_id]["timestamp"] = ts
        devices[device_id]["objectsInFrame"] = random.randint(0, 4)
        devices[device_id]["avgProcessingMs"] = event["inferenceMs"]
    return event


def get_events(since: int = None, limit: int = 20) -> List[Dict[str, Any]]:
    result = []
    for ev in list(events):
        if since and ev["timestamp"] <= since:
            continue
        result.append(ev)
        if len(result) >= limit:
            break
    return result


def add_sse_subscriber() -> asyncio.Queue:
    q = asyncio.Queue()
    sse_subscribers.append(q)
    return q


def remove_sse_subscriber(q: asyncio.Queue) -> None:
    try:
        sse_subscribers.remove(q)
    except ValueError:
        pass


def add_ws(ws: WebSocket) -> None:
    ws_connections.append(ws)


def remove_ws(ws: WebSocket) -> None:
    try:
        ws_connections.remove(ws)
    except ValueError:
        pass


async def publish_event(event: Dict[str, Any]):
    # push to SSE queues
    for q in list(sse_subscribers):
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            pass

    # broadcast to websockets
    data = json.dumps({"topic": "events", "timestamp": event["timestamp"], "payload": event})
    for ws in list(ws_connections):
        try:
            await ws.send_text(data)
        except Exception:
            try:
                ws_connections.remove(ws)
            except ValueError:
                pass


async def event_producer(stop_event: asyncio.Event = None):
    # produce events every ~1-3 seconds
    while stop_event is None or not stop_event.is_set():
        await asyncio.sleep(random.uniform(1.0, 3.0))
        if not devices:
            continue
        device_id = random.choice(list(devices.keys()))
        ev = create_event(device_id)
        await publish_event(ev)


def get_telemetry(device: str = None) -> Dict[str, Any]:
    if device and device in devices:
        return devices[device]
    # default: return first device
    if devices:
        return next(iter(devices.values()))
    return {}


def get_sensors(device: str = None) -> Dict[str, Any]:
    d = get_telemetry(device)
    return {"device": d.get("device"), "timestamp": d.get("timestamp"), "components": d.get("components", [])}


def get_camera(cameraId: str) -> Dict[str, Any]:
    # find device with cameraId
    for d in devices.values():
        if d.get("cameraId") == cameraId:
            frameId = random.randint(10000, 99999)
            det = {
                "id": f"det-{frameId}",
                "waste": random.choice(["Plastic", "Paper", "Glass"]),
                "confidence": round(random.uniform(0.7, 0.99), 3),
                "bbox": {"x": round(random.random(), 2), "y": round(random.random(), 2), "w": round(random.random(), 2), "h": round(random.random(), 2)},
                "inferenceMs": random.randint(20, 120),
            }
            return {
                "cameraId": cameraId,
                "resolution": "1080p",
                "fps": 30,
                "latencyMs": random.randint(20, 80),
                "frameId": frameId,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "streamUrl": f"/api/live/camera/{cameraId}/stream.m3u8",
                "model": "sortify-v2.3",
                "detections": [det],
            }
    return {"cameraId": cameraId, "detections": []}


def get_summary() -> Dict[str, Any]:
    now = now_ms()
    # events per minute: count events in last 60s
    cutoff = now - 60_000
    count = sum(1 for e in events if e["timestamp"] >= cutoff)
    last = events[0] if len(events) > 0 else None
    avg_proc = int(sum(e.get("inferenceMs", 0) for e in list(events)[:100]) / (min(100, len(events)) or 1))
    return {
        "streaming": True,
        "connectedDevices": len(devices),
        "eventsPerMinute": count,
        "lastPrediction": last,
        "avgProcessingMs": avg_proc,
        "modelVersion": "sortify-v2.3",
    }


# initialize sample devices on import
init_sample_devices()
