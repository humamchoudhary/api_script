# Smarttive Timeseries Fetcher

Fetch timeseries data from the Smarttive API for a list of devices and export to CSV, then split into Excel chunks.

---

## Files

| File | Purpose |
|------|---------|
| `demo_server.py` | Local mock API server for testing |
| `get_all.py` | Login + fetch a single endpoint + save raw JSON |
| `timeseries.py` | Login + fetch timeseries for all devices + save to one CSV |
| `compare.py` | Check which device IDs from `devices_list.json` are present/missing in the CSV |
| `seperator.py` | Split the output CSV into chunks of 500 devices per Excel file |
| `devices_list.json` | Input — list of device IDs to fetch |
| `requirements.txt` | Python dependencies |

---

## Setup

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Create a `.env` file** in the project folder:
```env
BASE_URL=http://localhost:5000   # or the real API URL
EMAIL=your@email.com
PASSWORD=yourpassword

DATA_PATH=devices_list.json      # input: list of devices
OUTPUT_CSV=output.csv            # output: all timeseries data

# Optional: time range in UTC milliseconds (defaults to last 24h)
TIME_FROM=1771977600000
TIME_TO=1774396800000
```

**3. `devices_list.json` format**
```json
[
  { "id": "6440307D4059A25A" },
  { "id": "7B2F1A9C3D8E4F01" }
]
```

---

## Workflow

### Step 1 — (Optional) Test locally with the demo server
```bash
python demo_server.py
```
Starts a mock API on `http://localhost:5000` with fake devices and timeseries data. Set `BASE_URL=http://localhost:5000` in `.env`.


### Step 2 — Fetch all devices
```bash
python get_all.py
```
- Logs in and fetches data for each device in `devices_list.json`
- Creates a `devices.json` file, containing all device ids

### Step 3 — Fetch timeseries for all devices
```bash
python timeseries.py
```
- Logs in and fetches data for each device in `devices_list.json`
- Appends all rows into a single `output.csv`
- Removes each device from `devices_list.json` on success
- Waits 3 seconds between requests
- If interrupted, re-running picks up from remaining devices

### Step 4 — Verify all devices made it into the CSV
```bash
python compare.py
```
Prints a report showing which device IDs are matched, missing, or unexpected in the CSV.

### Step 5 — Split CSV into Excel chunks
```bash
python seperator.py
```
Splits `output.csv` into multiple `.xlsx` files, each containing up to **500 devices** worth of data.

---

## Notes

- All timestamps are in **UTC** — no timezone conversion applied
- The CSV includes a `device_id` column to identify rows per device
- `output.csv` is **appended to** on every run, never overwritten
- Failed devices are skipped and kept in `devices_list.json` for retry
