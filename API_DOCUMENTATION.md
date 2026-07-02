# Sportify Backend API Documentation

Base URL: `https://<your-backend>`

> Live Monitoring frontend consumes APIs under `/api`.

## API Base

- `GET /api/`
  - Response: `{ "message": "Welcome to Sportify API" }`

## Live Monitoring Endpoints

### 1. `GET /api/live/stream`

- Transport: Server-Sent Events (SSE)
- Content-Type: `text/event-stream`
- Use this endpoint to receive live detection events pushed from the backend.
- Each event is sent as a single `data:` payload.

Sample SSE payload:
```text
data: {"id":"EVT-1730000000000-42","timestamp":1730000000000,"device":"ESP32-014","bin":"BIN-0087","area":"Sector B - Recycling","waste":"Plastic","confidence":0.964,"weightKg":0.42,"inferenceMs":78,"frameId":28417}

```

Event object fields:
- `id`: string
- `timestamp`: number (ms since epoch)
- `device`: string
- `bin`: string
- `area`: string
- `waste`: string (`Plastic`, `Paper`, `Metal`, `Organic`, `Glass`, `E-Waste`, `Cardboard`)
- `confidence`: number
- `weightKg`: number
- `inferenceMs`: number
- `frameId`: number

### 1a. Polling fallback: `GET /api/live/events`

- Query params:
  - `since` (optional): timestamp in ms
  - `limit` (optional): number, default `20`

Response:
```json
{
  "count": 12,
  "generatedAt": 1730000000000,
  "data": [ /* Event[] */ ]
}
```

### 2. `GET /api/live/telemetry`

- Query params:
  - `device` (optional): e.g. `ESP32-014`

Response:
```json
{
  "device": "ESP32-014",
  "timestamp": 1730000000000,
  "distanceCm": 12,
  "metalDetected": false,
  "irActive": true,
  "servoAngle": 90,
  "wifiDbm": -55,
  "cloudConnected": true,
  "objectsInFrame": 2,
  "avgProcessingMs": 78
}
```

### 3. `GET /api/live/sensors`

- Query params:
  - `device` (optional)

Response:
```json
{
  "device": "ESP32-014",
  "timestamp": 1730000000000,
  "components": [
    { "name": "ESP32",        "type": "mcu",     "online": true,  "detail": "240 MHz",     "value": null },
    { "name": "Camera",       "type": "camera",  "online": true,  "detail": "OV5640 1080p","value": "30 fps" },
    { "name": "IR Sensor",    "type": "ir",      "online": true,  "detail": "TCRT5000",    "value": "active" },
    { "name": "Metal Sensor", "type": "metal",   "online": true,  "detail": "LDC1000",     "value": "none" },
    { "name": "Servo Motor",  "type": "servo",   "online": true,  "detail": "MG996R 180°", "value": "90°" },
    { "name": "Wi-Fi",        "type": "wifi",    "online": true,  "detail": "-52 dBm",     "value": -52 },
    { "name": "Cloud",        "type": "cloud",   "online": false, "detail": "Reconnecting","value": null }
  ]
}
```

### 4. `GET /api/live/camera/{cameraId}`

Response:
```json
{
  "cameraId": "CAM-01",
  "resolution": "1080p",
  "fps": 30,
  "latencyMs": 42,
  "frameId": 28417,
  "timestamp": "2026-07-02T12:34:56Z",
  "streamUrl": "https://<your-backend>/api/live/camera/CAM-01/stream.m3u8",
  "model": "sortify-v2.3",
  "detections": [
    {
      "id": "det-1",
      "waste": "Plastic",
      "confidence": 0.964,
      "bbox": { "x": 0.32, "y": 0.28, "w": 0.36, "h": 0.44 },
      "inferenceMs": 42
    }
  ]
}
```

### 5. `GET /api/live/summary`

Response:
```json
{
  "streaming": true,
  "connectedDevices": 47,
  "eventsPerMinute": 128,
  "lastPrediction": {
    "waste": "Plastic",
    "confidence": 0.964,
    "inferenceMs": 42,
    "frameId": 28417
  },
  "avgProcessingMs": 78,
  "modelVersion": "sortify-v2.3"
}
```

## WebSocket Envelope

The WebSocket endpoint is:
- `ws://<your-backend>/api/live/ws/live`

Envelope shape:
```json
{
  "topic": "events" | "telemetry" | "sensors" | "camera",
  "device": "ESP32-014",
  "timestamp": 1730000000000,
  "payload": { /* corresponding response object */ }
}
```

## Common Response Requirements

- `Content-Type: application/json` for JSON endpoints
- `Cache-Control: no-store`
- CORS enabled
- Auth header placeholder: `Authorization: Bearer <jwt>`

## Error Format

If an error occurs, the response will be:
```json
{
  "error": {
    "code": "DEVICE_OFFLINE",
    "message": "ESP32-014 is offline",
    "status": 503
  }
}
```

## Notes for Frontend

- Prefer SSE for live detection events.
- Use polling fallback at `/api/live/events` if SSE is unavailable.
- Use `/api/live/telemetry?device=<deviceId>` and `/api/live/sensors?device=<deviceId>` for panel refresh.
- Camera metadata is available from `/api/live/camera/{cameraId}`.
- Summary card data comes from `/api/live/summary`.
