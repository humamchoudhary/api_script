"""
Dummy server mimicking:
  POST /auth/sign_in
  GET  /devices/timeseries
  GET  /devices/all

Run:
    pip install flask
    python dummy_server.py

Server listens on http://localhost:5000
Set BASE_URL=http://localhost:5000 in your .env
"""

import random
import time
from datetime import datetime, timezone
from functools import wraps
import os
from dotenv import load_dotenv

load_dotenv()
from flask import Flask, jsonify, request

app = Flask(__name__)

# ── Fake credentials ──────────────────────────────────────────────────────────
VALID_EMAIL = os.environ["EMAIL"]
VALID_PASSWORD = os.environ["PASSWORD"]
FAKE_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.DUMMY_TOKEN"

# ── Fake devices ──────────────────────────────────────────────────────────────
DEVICES = [
    {
        "id": "6440307D4059A25A",
        "name": "Sensor Alpha",
        "location": "Building A",
        "type": "temperature",
    },
    {
        "id": "7B2F1A9C3D8E4F01",
        "name": "Sensor Beta",
        "location": "Building B",
        "type": "humidity",
    },
    {
        "id": "A1B2C3D4E5F60001",
        "name": "Sensor Gamma",
        "location": "Rooftop",
        "type": "pressure",
    },
    {
        "id": "FF00AA11BB22CC33",
        "name": "Sensor Delta",
        "location": "Basement",
        "type": "co2",
    },
]


# ── Auth middleware ───────────────────────────────────────────────────────────


def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth.split(" ", 1)[1] != FAKE_TOKEN:
            return (
                jsonify({"error": "Unauthorized. Provide a valid Bearer token."}),
                401,
            )
        return f(*args, **kwargs)

    return decorated


# ── Helper: generate fake timeseries rows ─────────────────────────────────────


def generate_timeseries(device_id: str, from_ms: int, to_ms: int) -> list[dict]:
    """Generate one reading every 15 minutes between from_ms and to_ms."""
    device = next((d for d in DEVICES if d["id"] == device_id), None)
    dev_type = device["type"] if device else "temperature"

    rows = []
    interval = 15 * 60 * 1000  # 15 minutes in ms
    ts = from_ms

    value_ranges = {
        "temperature": (18.0, 40.0),
        "humidity": (30.0, 90.0),
        "pressure": (980.0, 1050.0),
        "co2": (400.0, 2000.0),
    }
    lo, hi = value_ranges.get(dev_type, (0.0, 100.0))

    while ts <= to_ms:
        rows.append(
            {
                "timestamp": ts,
                "device_id": device_id,
                "value": round(random.uniform(lo, hi), 2),
                "unit": {
                    "temperature": "°C",
                    "humidity": "%",
                    "pressure": "hPa",
                    "co2": "ppm",
                }.get(dev_type, ""),
                "status": random.choice(["ok", "ok", "ok", "warning"]),
            }
        )
        ts += interval

    return rows


# ── Routes ────────────────────────────────────────────────────────────────────


@app.post("/auth/sign_in")
def sign_in():
    body = request.get_json(silent=True) or {}
    email = body.get("email", "")
    password = body.get("password", "")

    if email != VALID_EMAIL or password != VALID_PASSWORD:
        return jsonify({"error": "Invalid email or password."}), 401

    return (
        jsonify(
            {
                "token": FAKE_TOKEN,
                "user": {
                    "id": 1,
                    "email": VALID_EMAIL,
                    "name": "Test User",
                },
            }
        ),
        200,
    )


@app.get("/devices/timeseries")
@require_auth
def timeseries():
    body = request.get_json(silent=True) or {}
    device_id = body.get("id")
    from_ms = body.get("from")
    to_ms = body.get("to")

    if not device_id or from_ms is None or to_ms is None:
        return (
            jsonify({"error": "Request body must include 'id', 'from', and 'to'."}),
            400,
        )

    if from_ms > to_ms:
        return jsonify({"error": "'from' must be before 'to'."}), 400

    rows = generate_timeseries(device_id, from_ms, to_ms)

    return (
        jsonify(
            {
                "device_id": device_id,
                "from": from_ms,
                "to": to_ms,
                "total": len(rows),
                "data": rows,
            }
        ),
        200,
    )


@app.get("/devices/all")
@require_auth
def all_devices():
    return (
        jsonify(
            {
                "total": len(DEVICES),
                "devices": DEVICES,
            }
        ),
        200,
    )


# ── Run ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 55)
    print("  Dummy Smarttive API Server")
    print("=" * 55)
    print(f"  Base URL  : http://localhost:5000")
    print(f"  Email     : {VALID_EMAIL}")
    print(f"  Password  : {VALID_PASSWORD}")
    print("=" * 55)
    app.run(debug=True, port=5000)
