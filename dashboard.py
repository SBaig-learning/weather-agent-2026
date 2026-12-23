import json
import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(layout="wide")
st.title("Campsite weather")

window = st.segmented_control("Show", ["Last 24 hours", "Last week"], default="Last 24 hours")

if window == "Last week":
    span = pd.Timedelta(days=7)
else:
    span = pd.Timedelta(hours=24)

# Read the agent's memory (read only, never write)
try:
    with open("agent_state.json") as f:
        state = json.load(f)
except FileNotFoundError:
    st.info("No readings yet.")
    st.stop()
except json.JSONDecodeError:
    st.error("Weather history is unreadable right now.")
    st.stop()

if not state["history"]:
    st.info("No readings yet.")
    st.stop()

# Readings into a table, with real times
df = pd.DataFrame(state["history"])
df["time"] = pd.to_datetime(df["time"])

# Keep only the chosen window
latest_time = df["time"].max()
cutoff = latest_time - span
last_24h = df[df["time"] >= cutoff].copy()

def to_f(c):
    return round(c * 9/5 + 32, 1)

# High and low, with times
hottest = last_24h.loc[last_24h["temp_c"].idxmax()]
coldest = last_24h.loc[last_24h["temp_c"].idxmin()]

# Packing advice (rules in °C, matching the stored data)
def packing_advice(low_c, high_c):
    advice = []
    if low_c < 18:
        advice.append("Pack warm layers: jacket, sweater, socks.")
    if high_c > 27:
        advice.append("Pack light: t-shirt, shorts, sun hat.")
    if not advice:
        advice.append("Mild day: a light layer is enough.")
    return advice

col1, col2, col3 = st.columns([1, 1, 2])
with col1:
    with st.container(border=True, height=120):
        st.metric(f":red[High, {hottest['time']:%a %I:%M %p}]", f"{to_f(hottest['temp_c'])} °F")

with col2:
    with st.container(border=True, height=120):
        st.metric(f":blue[Low, {coldest['time']:%a %I:%M %p}]", f"{to_f(coldest['temp_c'])} °F")    

with col3:
    with st.container(border=True, height = 120):
        st.caption("What to pack")
        for tip in packing_advice(coldest["temp_c"], hottest["temp_c"]):
            st.write(tip)
            
            

# Chart of the day
last_24h["temp_f"] = to_f(last_24h["temp_c"])
fig = px.line(last_24h, x="time", y="temp_f",
                labels={"time": "Time", "temp_f": "Temperature (°F)"})
fig.update_traces(mode = "lines+markers", line_color = "#2f6f4f", line_width = 3)
fig.add_scatter(x=[hottest["time"]], y=[to_f(hottest["temp_c"])], mode="markers",
                marker=dict(color="#c0392b", size=14), name="High")
fig.add_scatter(x=[coldest["time"]], y=[to_f(coldest["temp_c"])], mode="markers",
                marker=dict(color="#2563eb", size=14), name="Low")
with st.container(border=True):
    st.plotly_chart(fig)





