import asyncio
import json
import random
import time
from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import engine, AsyncSessionLocal
from app.models.base import Base
from app.models.live import Device, Component, Event, CameraFeed


async def init_schema():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


def now_ms() -> int:
    return int(time.time() * 1000)


async def seed_data():
    async with AsyncSessionLocal() as session:
        await session.execute(delete(Component))
        await session.execute(delete(Event))
        await session.execute(delete(CameraFeed))
        await session.execute(delete(Device))

        devices = []
        for i in range(1, 6):
            device_id = f"ESP32-{100+i:03d}"
            camera_id = f"CAM-{i:02d}"
            device = Device(
                device_id=device_id,
                camera_id=camera_id,
                timestamp=now_ms(),
                distance_cm=random.randint(5, 60),
                metal_detected=random.choice([False, True]),
                ir_active=random.choice([True, False]),
                servo_angle=random.choice([0, 45, 90, 135, 180]),
                wifi_dbm=random.randint(-80, -40),
                cloud_connected=random.choice([True, False]),
                objects_in_frame=random.randint(0, 4),
                avg_processing_ms=random.randint(20, 200),
            )
            session.add(device)
            devices.append(device)

        await session.flush()

        for device in devices:
            comps = [
                Component(device_id=device.id, name="ESP32", type="mcu", online=True, detail="240 MHz", value=None),
                Component(device_id=device.id, name="Camera", type="camera", online=True, detail="OV5640 1080p", value="30 fps"),
                Component(device_id=device.id, name="IR Sensor", type="ir", online=True, detail="TCRT5000", value="active"),
                Component(device_id=device.id, name="Metal Sensor", type="metal", online=True, detail="LDC1000", value="none"),
                Component(device_id=device.id, name="Servo Motor", type="servo", online=True, detail="MG996R 180°", value="90°"),
                Component(device_id=device.id, name="Wi-Fi", type="wifi", online=True, detail="-52 dBm", value="-52"),
                Component(device_id=device.id, name="Cloud", type="cloud", online=False, detail="Reconnecting", value=None),
            ]
            session.add_all(comps)

        await session.flush()

        events = []
        waste_types = ["Plastic", "Paper", "Metal", "Organic", "Glass", "E-Waste", "Cardboard"]
        for _ in range(120):
            device = random.choice(devices)
            ts = now_ms() - random.randint(0, 120_000)
            events.append(
                Event(
                    event_id=f"EVT-{ts}-{random.randint(1,999)}",
                    timestamp=ts,
                    device_id=device.id,
                    bin=f"BIN-{random.randint(1,9999):04d}",
                    area=random.choice(["Sector A - General", "Sector B - Recycling", "Sector C - Organic"]),
                    waste=random.choice(waste_types),
                    confidence=round(random.uniform(0.7, 0.99), 3),
                    weight_kg=round(random.uniform(0.05, 2.5), 3),
                    inference_ms=random.randint(20, 200),
                    frame_id=random.randint(10000, 99999),
                )
            )
        session.add_all(events)

        for device in devices:
            feed = CameraFeed(
                camera_id=device.camera_id,
                resolution="1080p",
                fps=30,
                latency_ms=random.randint(20, 80),
                frame_id=random.randint(10000, 99999),
                timestamp=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                stream_url=f"/api/live/camera/{device.camera_id}/stream.m3u8",
                model="sortify-v2.3",
                detections=[
                    {
                        "id": f"det-{random.randint(1000,9999)}",
                        "waste": random.choice(["Plastic", "Paper", "Glass"]),
                        "confidence": round(random.uniform(0.7, 0.99), 3),
                        "bbox": {"x": round(random.random(), 2), "y": round(random.random(), 2), "w": round(random.random(), 2), "h": round(random.random(), 2)},
                        "inferenceMs": random.randint(20, 120),
                    }
                ],
            )
            session.add(feed)

        await session.commit()


async def main():
    await init_schema()
    await seed_data()


if __name__ == "__main__":
    asyncio.run(main())
