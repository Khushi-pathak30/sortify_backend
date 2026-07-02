"""Generate seed data for Sportify live APIs.

This writes a `seed_db.json` file with devices and initial events. You can
replace this with a proper DB seed that uses connection credentials from
environment variables later.
"""
import json
import random
import time

def now_ms():
    return int(time.time() * 1000)


def make_devices(n=5):
    devices = {}
    for i in range(1, n+1):
        dev_id = f"ESP32-{100+i:03d}"
        devices[dev_id] = {
            "device": dev_id,
            "timestamp": now_ms(),
            "distanceCm": random.randint(5, 60),
            "metalDetected": random.choice([False, True]),
            "irActive": random.choice([True, False]),
            "servoAngle": random.choice([0, 45, 90, 135, 180]),
            "wifiDbm": random.randint(-80, -40),
            "cloudConnected": random.choice([True, False]),
            "objectsInFrame": random.randint(0, 4),
            "avgProcessingMs": random.randint(20, 200),
            "components": [],
            "cameraId": f"CAM-{i:02d}",
        }
    return devices


def make_events(devices, count=50):
    evs = []
    waste_types = ["Plastic", "Paper", "Metal", "Organic", "Glass", "E-Waste", "Cardboard"]
    keys = list(devices.keys())
    for _ in range(count):
        ts = now_ms() - random.randint(0, 60_000)
        device = random.choice(keys)
        evs.append({
            "id": f"EVT-{ts}-{random.randint(1,999)}",
            "timestamp": ts,
            "device": device,
            "bin": f"BIN-{random.randint(1,9999):04d}",
            "area": random.choice(["Sector A - General", "Sector B - Recycling", "Sector C - Organic"]),
            "waste": random.choice(waste_types),
            "confidence": round(random.uniform(0.7, 0.99), 3),
            "weightKg": round(random.uniform(0.05, 2.5), 3),
            "inferenceMs": random.randint(20, 200),
            "frameId": random.randint(10000, 99999),
        })
    # sort descending
    evs.sort(key=lambda e: e["timestamp"], reverse=True)
    return evs


def main():
    devices = make_devices(6)
    events = make_events(devices, count=200)
    out = {"devices": devices, "events": events}
    with open("seed_db.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote seed_db.json with", len(devices), "devices and", len(events), "events")


if __name__ == "__main__":
    main()
