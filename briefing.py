import json
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

LAT, LON = 38.94, -119.98   # your campsite
PLACE = "Lake Tahoe"
PLANS = "Day hike tomorrow, starting around 8 a.m., back by early afternoon."
MODEL = "gpt-6-luna"  # the exact API name from your OpenAI account

# 1. Tomorrow's forecast from Open-Meteo (free, no key)
url = ("https://api.open-meteo.com/v1/forecast"
       f"?latitude={LAT}&longitude={LON}"
       "&daily=temperature_2m_max,temperature_2m_min,"
       "precipitation_probability_max,wind_speed_10m_max"
       "&timezone=auto&forecast_days=2")
r = requests.get(url, timeout=30)
r.raise_for_status()
daily = r.json()["daily"]
zone = ZoneInfo(r.json()["timezone"])   # the campsite's own time zone
tomorrow = {name: values[1] for name, values in daily.items()}

# 2. The prompt: numbers, plans, and what we want back
prompt = f"""You are a camping assistant. Location: {PLACE}.
Camper's plans: {PLANS}
Tomorrow's forecast (°C, %, km/h): {json.dumps(tomorrow)}
Write a short morning briefing, under 120 words: suggest 2 or 3 well-known
hikes near {PLACE} that suit the weather and plans, the best time to start,
and what to wear. Tell the camper to check trail conditions locally.
Don't invent closures or ratings you're unsure of."""

# 3. Ask OpenAI (one call, with up to 3 tries if busy)
key = os.environ.get("OPENAI_API_KEY")
if not key:
    print("No OPENAI_API_KEY set.")
    raise SystemExit(1)

for attempt in range(3):
    resp = requests.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": MODEL, "input": prompt},
        timeout=60,
    )
    if resp.status_code not in (429, 500, 503):
        break
    print(f"OpenAI busy ({resp.status_code}), retrying...")
    time.sleep(30 * (attempt + 1))

if not resp.ok:
    print("OpenAI said:", resp.text)   # the full explanation, printed above the error
resp.raise_for_status()

# The reply holds a list of output items; the text sits inside the "message" item
text = ""
for item in resp.json()["output"]:
    if item["type"] == "message":
        text = item["content"][0]["text"]

if not text:
    raise SystemExit("The model sent no text, so the old briefing stays.")

# 4. Save it for the dashboard page to read
with open("briefing.json", "w") as f:
    json.dump({
        "made_at": datetime.now(zone).replace(tzinfo=None).isoformat(timespec="minutes"),
        "date": tomorrow["time"],
        "forecast": tomorrow,
        "briefing": text,
    }, f, indent=2)

print(text)
