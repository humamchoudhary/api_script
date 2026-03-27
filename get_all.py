"""
Save All Devices — Signin, call a protected endpoint, and save the response as JSON.

Environment variables (set in .env or your shell):
    BASE_URL
    USERNAME
    PASSWORD
    DATA_PATH
"""

import os
import json
import requests
from dotenv import load_dotenv  # pip install python-dotenv

load_dotenv()

BASE_URL = os.environ["BASE_URL"].rstrip("/")
EMAIL = os.environ["EMAIL"]
PASSWORD = os.environ["PASSWORD"]
DATA_PATH = os.getenv("DATA_PATH", "data.json")

# ── 1. Login ──────────────────────────────────────────────────────────────────


def login() -> str:
    """Authenticate and return the access token."""
    url = f"{BASE_URL}/auth/sign_in"  # ← adjust endpoint if needed
    payload = {
        "email": EMAIL,
        "password": PASSWORD,
    }

    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()

    token = response.json().get("token")
    if not token:
        raise ValueError(f"No 'token' key in login response: {response.json()}")

    print(f"[✓] Logged in successfully.")
    return token


# ── 2. Fetch protected data ───────────────────────────────────────────────────


def fetch_data(token: str) -> dict | list:
    """Call the protected endpoint and return the parsed JSON."""
    url = f"{BASE_URL}/devices/all"  # ← adjust endpoint if needed
    headers = {
        "Authorization": f"Bearer {token}",  # ← change scheme if needed
        "Accept": "application/json",
    }

    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    if not data.get("devices"):
        raise ValueError(f"Devices not found: {data}")
    print(f"[✓] Data fetched  (status {response.status_code}).")
    return data.get("devices")


# ── 3. Save to JSON ───────────────────────────────────────────────────────────


def save_json(data: dict | list, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[✓] Data saved to '{path}'.")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    token = login()
    data = fetch_data(token)
    save_json(data, DATA_PATH)
