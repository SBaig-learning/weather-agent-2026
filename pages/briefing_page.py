import json
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st

st.set_page_config(page_title="Camp briefing", page_icon="🥾", layout="wide")
st.title("Tomorrow's camp briefing")

# Read the saved briefing (read only: briefing.py writes it once a day)
try:
    with open("briefing.json") as f:
        b = json.load(f)
except FileNotFoundError:
    st.info("No briefing yet. Run the Daily Briefing workflow.")
    st.stop()
except json.JSONDecodeError:
    st.error("The briefing file is unreadable right now.")
    st.stop()

fc = b["forecast"]

def to_f(c):
    return round(c * 9/5 + 32, 1)

def to_mph(kmh):
    return round(kmh * 0.621, 1)

st.caption(f"For {b['date']} · written {b['made_at']}")

# Say so if the daily run has stopped working
today = datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
if b["date"] < today:
    st.warning("This briefing is out of date. Check the Daily Briefing workflow in the Actions tab.")

# The evidence: tomorrow's forecast numbers
col1, col2, col3, col4 = st.columns(4)
with col1:
    with st.container(border=True):
        st.metric(":red[High]", f"{to_f(fc['temperature_2m_max'])} °F")
with col2:
    with st.container(border=True):
        st.metric(":blue[Low]", f"{to_f(fc['temperature_2m_min'])} °F")
with col3:
    with st.container(border=True):
        st.metric("Chance of rain", f"{fc['precipitation_probability_max']} %")
with col4:
    with st.container(border=True):
        st.metric("Strongest wind", f"{to_mph(fc['wind_speed_10m_max'])} mph")

# The AI's claim: the briefing itself
with st.container(border=True):
    st.markdown(b["briefing"])

st.caption("Written by an AI model. Check its advice against the numbers above, "
           "and check trail conditions locally before you go.")
