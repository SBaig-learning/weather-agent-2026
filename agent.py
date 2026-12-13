import json
import requests
import os

def send_discord(message):
    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        print("No webhook set. Would have sent:", message)
        return
    requests.post(url, json={"content": message})

URL = "https://api.open-meteo.com/v1/forecast?latitude=37.7456&longitude=-119.5936&current=temperature_2m&timezone=America/Los_Angeles"
STATE_FILE = "agent_state.json"

# 1. FETCH: send the request, open the envelope, pull out the reading
response = requests.get(URL)
print("API status:", response.status_code)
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

# 3. ADD: only if it's a new reading (the guard protects the first run)
if state["history"] and state["history"][-1]["time"] == reading["time"]:
    print("No new data since the last reading - nothing to do.")
else:
    state["history"].append(reading)

# 4. SAVE: write the notebook back
with open(STATE_FILE, "w") as f:
    json.dump(state, f, indent=2)

print("Readings in memory:", len(state["history"]))

send_discord(f"Test: agent ran, temperature {reading['temp_c']} °C")
