"""Streamlit app: scanner checkout line simulator (SCM 478 class project).

Run locally:  streamlit run app.py
Uses the model in simulation.py and the 50 observations in data/observations.csv.
Inputs are illustrative, not measured.
"""
import random
from pathlib import Path

import streamlit as st

from simulation import LIMIT, PERIODS_PER_YEAR, WAGE, average, load

st.set_page_config(page_title="Scanner Line Simulator", layout="wide")

GAPS, CHECKS = load(Path(__file__).parent / "data" / "observations.csv")
MEAN_GAP = sum(GAPS) / len(GAPS)
MEAN_CK = sum(CHECKS) / len(CHECKS)


def scaled(values, factor):
    return [v * factor for v in values]


def example_shift(rng, gaps, checks, employees, stations):
    """One shift, returning (arrival, start) per person and the finish time."""
    t, free, events, finish = 0.0, [0.0] * stations, [], 0.0
    for _ in range(employees):
        t += rng.choice(gaps)
        k = min(range(stations), key=free.__getitem__)
        start = max(t, free[k])
        free[k] = start + rng.choice(checks)
        events.append((t, start))
        finish = max(finish, free[k])
    return events, finish


st.title("Scanner Line Simulator")
st.caption("Order selectors line up for handheld scanners at the start of a shift. "
           "Change the setup and see how long people wait. Illustrative inputs for a class project.")

with st.sidebar:
    st.header("Setup")
    stations = st.radio("Checkout stations (proposed)", [1, 2, 3], index=1, horizontal=True)
    employees = st.slider("Employees in the shift", 10, 80, 40)
    gap = st.slider("Average seconds between arrivals", 10.0, 60.0, round(MEAN_GAP, 1), 0.1)
    ck = st.slider("Average seconds per checkout", 15.0, 90.0, round(MEAN_CK, 1), 0.1)
    reps = st.select_slider("Simulated shifts to average", options=[200, 500, 1000, 2000], value=1000)
    seed = st.number_input("Random seed", value=478, step=1)

gaps = scaled(GAPS, gap / MEAN_GAP)
checks = scaled(CHECKS, ck / MEAN_CK)


@st.cache_data(show_spinner=False)
def run(employees, stations, gap, ck, reps, seed):
    rng = random.Random(int(seed))
    g, c = scaled(GAPS, gap / MEAN_GAP), scaled(CHECKS, ck / MEAN_CK)
    return average(rng, g, c, employees, 1, reps), average(rng, g, c, employees, stations, reps)


today, proposed = run(employees, stations, gap, ck, reps, seed)

rho1 = ck / gap
rho_s = rho1 / stations
if rho_s > 1:
    st.warning(f"Checkout is {rho1:.2f}x the arrival gap. With {stations} station(s) utilization is "
               f"{rho_s:.2f}, above 1.0, so the line keeps growing.")
else:
    st.success(f"Checkout is {rho1:.2f}x the arrival gap. With {stations} station(s) utilization is "
               f"{rho_s:.2f}, under 1.0, so the line can keep up.")

st.subheader(f"Average of {reps:,} simulated shifts")
c1, c2 = st.columns(2)
for col, label, r in ((c1, "Today: 1 station", today), (c2, f"Proposed: {stations} station(s)", proposed)):
    with col:
        st.markdown(f"**{label}**")
        a, b = st.columns(2)
        a.metric("Average wait", f"{r['avg_wait_sec']:.0f} sec")
        b.metric(f"Waiting over {LIMIT} sec", f"{r['pct_over_limit']:.0%}")
        a.metric("Time to finish", f"{r['finish_min']:.1f} min")
        b.metric("Cost per shift", f"${r['cost']:.2f}",
                 help=f"${r['lost_labor']:.2f} waiting + ${r['attendant']:.2f} extra attendant")

if stations == 1:
    st.info("Pick 2 or 3 stations in the sidebar to compare against today.")
else:
    net = (today["cost"] - proposed["cost"]) * PERIODS_PER_YEAR
    st.success(f"Net benefit: **${net:,.0f} per year** = (today's cost - proposed cost) x {PERIODS_PER_YEAR} shifts. "
               "An estimate of recovered work time, not payroll savings.")

st.subheader("One example shift: people waiting in line")
if "shift_seed" not in st.session_state:
    st.session_state.shift_seed = 1
if st.button("Show a new example shift"):
    st.session_state.shift_seed += 1

rng = random.Random(st.session_state.shift_seed)
ev1, fin1 = example_shift(random.Random(st.session_state.shift_seed), gaps, checks, employees, 1)
ev2, fin2 = example_shift(random.Random(st.session_state.shift_seed + 1000), gaps, checks, employees, stations)
tmax = int(max(fin1, fin2) // 10 * 10 + 10)


def curve(events):
    return [sum(1 for arr, start in events if arr <= t < start) for t in range(0, tmax + 1, 10)]


import pandas as pd  # installed with Streamlit

df = pd.DataFrame({"Minutes into the shift": [t / 60 for t in range(0, tmax + 1, 10)],
                   "1 station": curve(ev1)})
if stations > 1:
    df[f"{stations} stations"] = curve(ev2)
st.line_chart(df, x="Minutes into the shift", y=[c for c in df.columns if c != "Minutes into the shift"],
              y_label="People waiting", color=["#c0392b", "#3f8a1d"][: len(df.columns) - 1])
st.caption("Each shift is random, so every example looks a little different. The averages above are what the slides use.")

st.subheader("How the model works")
st.markdown(
    "1. Start with 50 observations of arrival gaps and checkout times.\n"
    "2. Build one random shift: for each person, draw a random arrival gap and checkout time.\n"
    "3. Each person takes the first station that frees up. Their wait is arrival to start of checkout.\n"
    f"4. Repeat many times and average. Cost = total wait / 3,600 x ${WAGE:.0f}, plus the extra attendant "
    f"at ${WAGE:.0f}/hr for the longer of 30 minutes or the time to finish."
)
with st.expander("Why does one station fall behind?"):
    st.write("Checkout takes 47.7 sec but a new person arrives every 22.9 sec. 47.7 / 22.9 = 2.08 "
             "(utilization). Above 1.0 the line keeps growing. Two stations give 1.04, which is still just over.")
with st.expander("Why 40 arrivals, not 10,000?"):
    st.write("A shift is 40 people. A 10,000-arrival run finds a long-run average, which only exists when "
             "utilization is under 1. Accuracy for the 40-person shift comes from repeating it many times.")
st.caption("Illustrative inputs for SCM 478. Not an official study; not endorsed by any company.")
