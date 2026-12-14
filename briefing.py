import json
import os
from datetime import datetime
import requests
import time

LAT, LON = 38.94, -119.98   # your campsite
PLACE = "Lake Tahoe"
PLANS = "Day hike tomorrow, starting around 8 a.m., back by early afternoon."
MODEL = "gemini-3.8-flash"  # check AI Studio for the current model name

# 1. Tomorrow's forecast from Open-Meteo (free, no key)
url = ("https://api.open-meteo.com/v1/forecast"
       f"?latitude={LAT}&longitude={LON}"
       "&daily=temperature_2m_max,temperature_2m_min,"
       "precipitation_probability_max,wind_speed_10m_max"
       "&timezone=auto&forecast_days=2")
r = requests.get(url)
daily = r.json()["daily"]
tomorrow = {name: values[1] for name, values in daily.items()}

# 2. The prompt: numbers, plans, and what we want back
prompt = f"""You are a camping assistant. Location: {PLACE}.
Camper's plans: {PLANS}
Tomorrow's forecast (°C, %, km/h): {json.dumps(tomorrow)}
Write a short morning briefing, under 120 words: suggest 2 or 3 well-known
hikes near {PLACE} that suit the weather and plans, the best time to start,
and what to wear. Tell the camper to check trail conditions locally.
Don't invent closures or ratings you're unsure of."""

# 3. Ask OpenAI (one call)
key = os.environ.get("OPENAI_API_KEY")
if not key:
    print("No OPENAI_API_KEY set.")
    raise SystemExit(1)

resp = requests.post(
    "https://api.openai.com/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}"},
    json={"model": "gpt-6-luna",
          "messages": [{"role": "user", "content": prompt}]},
    timeout=60,
)
resp.raise_for_status()
text = resp.json()["choices"][0]["message"]["content"]

resp = requests.post(
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
    headers={"x-goog-api-key": key},
    json={"contents": [{"parts": [{"text": prompt}]}]},
    timeout=60,
)


for attempt in range(3):            # try up to 3 times
    resp = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": key},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    if resp.status_code not in (429, 503):   # busy or rate-limited? then wait and retry
        break
    print(f"Gemini busy ({resp.status_code}), waiting before retry {attempt + 1}...")
    time.sleep(30 * (attempt + 1))  # wait 30 s, then 60 s
resp.raise_for_status()             # still failing after 3 tries? stop with a clear error
text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]

# 4. Save it for the dashboard page to read
with open("briefing.json", "w") as f:
    json.dump({
        "made_at": datetime.now().isoformat(timespec="minutes"),
        "date": tomorrow["time"],
        "forecast": tomorrow,
        "briefing": text,
    }, f, indent=2)

print(text)
