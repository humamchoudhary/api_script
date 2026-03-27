"""
Pooled timeseries fetch — Signin, call a protected endpoint, and save the response as JSON.
Environment variables (set in .env or your shell):
    BASE_URL
    EMAIL
    PASSWORD
    DATA_PATH       — path to devices JSON file (default: devices.json)
    OUTPUT_CSV      — path to the combined output CSV (default: output.csv)
    TIME_FROM       — start time in UTC ms (default: 24h ago)
    TIME_TO         — end time in UTC ms (default: now)
"""

import os
import json
import time
import csv
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv  # pip install python-dotenv

load_dotenv()

BASE_URL = os.environ["BASE_URL"].rstrip("/")
EMAIL = os.environ["EMAIL"]
PASSWORD = os.environ["PASSWORD"]
DATA_PATH = os.getenv("DATA_PATH", "devices.json")
OUTPUT_CSV = os.getenv("OUTPUT_CSV", "output.csv")

# Default time range: last 24 hours (in UTC ms)
_now = int(datetime.now(timezone.utc).timestamp() * 1000)
TIME_FROM = int(os.getenv("TIME_FROM", str(_now - 86_400_000)))
TIME_TO = int(os.getenv("TIME_TO", str(_now)))


# ── 1. Login ──────────────────────────────────────────────────────────────────


def login() -> str:
    """Authenticate and return the access token."""
    url = f"{BASE_URL}/auth/sign_in"
    payload = {"email": EMAIL, "password": PASSWORD}

    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()

    token = response.json().get("token")
    if not token:
        raise ValueError(f"No 'token' key in login response: {response.json()}")

    print("[✓] Logged in successfully.")
    return token


# ── 2. Fetch timeseries for a single device ───────────────────────────────────


def fetch_data(token: str, device_id: str, time_range: dict) -> dict | list:
    """Call the protected endpoint and return the parsed JSON."""
    url = f"{BASE_URL}/devices/timeseries"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    json_data = {
        "id": device_id,
        "from": time_range["from"],
        "to": time_range["to"],
    }

    response = requests.get(url, headers=headers, timeout=30, json=json_data)
    response.raise_for_status()

    print(f"  [✓] Data fetched (status {response.status_code}).")
    return response.json()


# ── 3. Save data rows as CSV ──────────────────────────────────────────────────


def ms_to_utc(ms: int) -> str:
    """Convert UTC milliseconds to a human-readable UTC string."""
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )


def append_to_csv(rows: list[dict], device_id: str, out_path: str) -> None:
    """Append rows (with a device_id column) to the shared CSV file."""
    if not rows:
        print(f"  [!] No rows to save for device {device_id}.")
        return

    # Convert timestamp and inject device_id into every row
    converted = []
    for row in rows:
        r = dict(row)
        if "timestamp" in r and isinstance(r["timestamp"], (int, float)):
            r["timestamp"] = ms_to_utc(int(r["timestamp"]))
        r = {"device_id": device_id, **r}  # prepend device_id column
        converted.append(r)

    file_exists = Path(out_path).exists()
    fieldnames = list(converted[0].keys())

    with open(out_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()  # write header only on first write
        writer.writerows(converted)

    print(f"  [✓] Appended {len(converted)} rows → {out_path}")


# ── 4. Load / persist the devices list ───────────────────────────────────────


def load_devices(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_devices(devices: list[dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(devices, f, indent=2)


# ── Main loop ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    token = login()
    devices = load_devices(DATA_PATH)

    time_range = {"from": TIME_FROM, "to": TIME_TO}
    print(
        f"\n[→] Processing {len(devices)} device(s)  |  "
        f"range: {ms_to_utc(TIME_FROM)}  →  {ms_to_utc(TIME_TO)}"
    )
    print(f"[→] Output CSV: {OUTPUT_CSV}\n")

    for i, device in enumerate(devices[:]):  # iterate a shallow copy
        device_id = device["id"]
        print(f"[{i+1}/{len(devices)}] Fetching device: {device_id}")

        try:
            result = fetch_data(token, device_id, time_range)

            rows = result.get("data", [])
            append_to_csv(rows, device_id, OUTPUT_CSV)

            # Remove this device from the live list and persist immediately
            devices = [d for d in devices if d["id"] != device_id]
            save_devices(devices, DATA_PATH)
            print(f"  [✓] Device {device_id} removed from {DATA_PATH}.")

        except requests.HTTPError as e:
            print(
                f"  [✗] HTTP error for {device_id}: {e} — skipping, device kept in list."
            )
        except Exception as e:
            print(
                f"  [✗] Unexpected error for {device_id}: {e} — skipping, device kept in list."
            )

        # Wait 3 seconds between requests (skip after the last one)
        if len(devices):
            print("SLEEP")
            time.sleep(3)

    print(f"\n[✓] Done. {len(devices)} device(s) remaining in {DATA_PATH}.")
