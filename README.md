# Sportify Backend

Minimal FastAPI backend for Sportify.

Run locally:

```bash
python3 -m pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Create database tables and seed sample API data:

```bash
python3 app/db/init_db.py
```

API root: `GET /api/`
