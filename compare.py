"""
Compare device list JSON against the output CSV.

Checks which device IDs from the JSON exist in the CSV and which are missing.

Environment variables (set in .env or your shell):
    DATA_PATH   — path to devices JSON file (default: devices.json)
    OUTPUT_CSV  — path to the combined CSV file (default: output.csv)
"""

import os
import json
import csv
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DATA_PATH = os.getenv("DATA_PATH", "devices_list.json")
OUTPUT_CSV = os.getenv("OUTPUT_CSV", "output.csv")


# ── Load devices from JSON ────────────────────────────────────────────────────


def load_device_ids(path: str) -> set[str]:
    if not Path(path).exists():
        raise FileNotFoundError(f"Device list not found: '{path}'")
    with open(path, "r", encoding="utf-8") as f:
        devices = json.load(f)
    return {d["id"] for d in devices}


# ── Load device IDs from CSV ──────────────────────────────────────────────────


def load_csv_ids(path: str) -> set[str]:
    if not Path(path).exists():
        raise FileNotFoundError(f"CSV file not found: '{path}'")
    ids = set()
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if "device_id" not in (reader.fieldnames or []):
            raise ValueError(
                f"CSV does not have a 'device_id' column. Found: {reader.fieldnames}"
            )
        for row in reader:
            ids.add(row["device_id"])
    return ids


import datetime


def save_missing(missing: set[str], output_path: str = "missing_devices.csv") -> None:
    if not missing:
        print("   (no missing devices to save)")
        return
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["device_id", "reported_at"])
        timestamp = datetime.datetime.now().isoformat()
        for dev_id in sorted(missing):
            writer.writerow([dev_id, timestamp])
    print(f"[✓] Missing IDs saved to: {output_path}")


# ── Compare ───────────────────────────────────────────────────────────────────


def compare(json_ids: set[str], csv_ids: set[str]) -> None:
    matched = json_ids & csv_ids  # in both
    missing = json_ids - csv_ids  # in JSON but not in CSV
    extra = csv_ids - json_ids  # in CSV but not in JSON

    total = len(json_ids)

    print("\n" + "=" * 55)
    print("  Device Comparison Report")
    print("=" * 55)
    print(f"  JSON devices  : {total}")
    print(f"  CSV  devices  : {len(csv_ids)}")
    print("=" * 55)

    print(f"\n✅ Matched ({len(matched)}/{total}):")
    if matched:
        for dev_id in sorted(matched):
            print(f"   {dev_id}")
    else:
        print("   (none)")

    print(f"\n❌ Missing from CSV ({len(missing)}/{total}):")
    if missing:
        for dev_id in sorted(missing):
            print(f"   {dev_id}")
    else:
        print("   (none — all devices present in CSV)")

    if extra:
        print(f"\n⚠️  In CSV but not in JSON ({len(extra)}):")
        for dev_id in sorted(extra):
            print(f"   {dev_id}")

    print("\n" + "=" * 55)
    print(
        f"  Summary: {len(matched)} matched | {len(missing)} missing | {len(extra)} extra"
    )
    print("=" * 55 + "\n")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    json_ids = load_device_ids(DATA_PATH)
    csv_ids = load_csv_ids(OUTPUT_CSV)
    compare(json_ids, csv_ids)

    missing = json_ids - csv_ids
    save_missing(missing)  # ← add this
