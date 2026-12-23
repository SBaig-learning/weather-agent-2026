import json
import requests
import os

def send_discord(message):
    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        print("No webhook set. Would have sent:", message)
        return
    result = requests.post(url, json={"content": message}, timeout=30)
    print("Discord status:", result.status_code)   # 204 means it was delivered

URL = "https://api.open-meteo.com/v1/forecast?latitude=37.7456&longitude=-119.5936&current=temperature_2m&timezone=America/Los_Angeles"
STATE_FILE = "agent_state.json"

# 1. FETCH: send the request, open the envelope, pull out the reading
response = requests.get(URL, timeout=30)
print("API status:", response.status_code)
response.raise_for_status()   # stop here if the API had a problem
data = response.json()
reading = {"time": data["current"]["time"], "temp_c": data["current"]["temperature_2m"]}
print("Reading:", reading)

# 2. REMEMBER: read the notebook, or start a new one on the first run
try:
    with open(STATE_FILE) as f:
        state = json.load(f)
except FileNotFoundError:
    print("No memory file yet - first run. Starting fresh.")
    state = {"history": []}
history = state["history"]
temp = reading["temp_c"]
alerts = []

if history:  # first run: nothing to compare with, so stay quiet
    previous = history[-1]["temp_c"]
    record_low = min(r["temp_c"] for r in history)
    record_high = max(r["temp_c"] for r in history)

    if temp < record_low:
        alerts.append(f"New record low: {temp} °C (old record {record_low} °C)")
    if temp > record_high:
        alerts.append(f"New record high: {temp} °C (old record {record_high} °C)")
    if previous > 0 and temp <= 0:
        alerts.append(f"Freeze alert: dropped to {temp} °C")
    if previous < 32 and temp >= 32:
        alerts.append(f"Heat alert: reached {temp} °C")

for message in alerts:
    send_discord(message)
    
# 3. ADD: only if it's a new reading (the guard protects the first run)
if state["history"] and state["history"][-1]["time"] == reading["time"]:
    print("No new data since the last reading - nothing to do.")
else:
    state["history"].append(reading)

# 4. SAVE: write the notebook back
with open(STATE_FILE, "w") as f:
    json.dump(state, f, indent=2)

print("Readings in memory:", len(state["history"]))

#send_discord(f"Test: agent ran, temperature {reading['temp_c']} °C")
