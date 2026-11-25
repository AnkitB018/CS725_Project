"""Road crash severity demo (Streamlit).   Run:  streamlit run app.py"""
import datetime
import json
import os

import pandas as pd
import streamlit as st

import config
import hospitals
import predict as P
import rules
from presets import PRESETS

st.set_page_config(page_title="Road Crash Severity Demo", page_icon="🚑", layout="wide")

# ------------------------------------------------------------------ form defaults
now = datetime.datetime.now()
DEFAULTS = dict(speed_kmh=50, road_class="City or local street",
                road_type="Single carriageway (one road, two directions)", junction=False, urban="City / town",
                light="Daylight" if 6 <= now.hour < 19 else "Dark - street lights on", weather="Clear", surface="Dry",
                hour=now.hour, n_car=1, n_two=0, n_truck=0, n_bus=0, n_van=0, n_cycle=0, n_escooter=0, n_other=0,
                ped=False, moto=False, cyc=False, child=False, n_cas=1, driver_age=0, casualty_age=0)
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def use_preset(name):
    for k, v in PRESETS[name].items():
        st.session_state[k] = v


@st.cache_data(ttl=3600, show_spinner="Looking up the place...")
def find_place(text):
    return hospitals.geocode(text)


@st.cache_data(ttl=3600, show_spinner="Looking up nearby hospitals...")
def find_hospitals(lat, lon, need_emergency):
    return hospitals.nearby(lat, lon, need_emergency)


# ------------------------------------------------------------------ header
st.title("🚑 Road Crash Severity Demo")
st.caption("A bystander answers a few questions about the crash. The model estimates how serious it is, "
           "suggests who to send and shows nearby hospitals.")

with st.sidebar:
    st.header("Model")
    model_name = st.selectbox("Model", ["gb", "lr"],
                              format_func=lambda m: {"gb": "Gradient Boosting (best)", "lr": "Logistic Regression"}[m])
    if f"{model_name}_{config.DEFAULT_MODE}" in P.available():
        info = P.load(model_name, config.DEFAULT_MODE)["info"]
        st.caption(f"Tested on 2025 UK crashes: Macro-F1 {info['test_macro_f1']}, AP Fatal {info['test_ap_fatal']}")
    compare_models = st.checkbox("Show Logistic Regression next to Gradient Boosting", value=True)

# ------------------------------------------------------------------ 1. location
st.subheader("1. Where is the crash?")
how = st.radio("How do you want to give the location?",
               ["Use my current location", "Search a place", "Pick a city"], horizontal=True, key="loc_how")
lat = lon = None
place = ""

if how == "Use my current location":
    try:
        from streamlit_geolocation import streamlit_geolocation
        st.caption("Click the button below and allow location access in your browser.")
        loc = streamlit_geolocation()
        if loc and loc.get("latitude") is not None:
            lat, lon, place = float(loc["latitude"]), float(loc["longitude"]), "your current location"
    except ImportError:
        st.info("The location add-on is not installed (pip install streamlit-geolocation). Use 'Search a place'.")
elif how == "Search a place":
    text = st.text_input("Place, area, landmark or address", placeholder="e.g. Connaught Place, Delhi",
                         key="place_text")
    if text.strip():
        found = find_place(text.strip())
        if found:
            lat, lon, place = found
        else:
            st.warning("Place not found (or no internet). Try a bigger area name, or enter coordinates below.")
else:
    city = st.selectbox("City", ["-- choose a city --"] + list(config.CITIES), key="city")
    if city in config.CITIES:
        (lat, lon), place = config.CITIES[city], city + " (city centre)"

with st.expander("Or type the coordinates yourself"):
    c1, c2 = st.columns(2)
    lat_txt = c1.text_input("Latitude", placeholder="e.g. 28.6139", key="lat_txt")
    lon_txt = c2.text_input("Longitude", placeholder="e.g. 77.2090", key="lon_txt")
    if lat_txt.strip() and lon_txt.strip():
        try:
            lat, lon, place = float(lat_txt), float(lon_txt), "typed coordinates"
        except ValueError:
            st.error("Coordinates must be numbers.")

if lat is not None:
    st.success(f"Location: {place} ({lat:.5f}, {lon:.5f})")
else:
    st.info("No location yet. The risk can still be assessed, but hospitals need a location.")

# ------------------------------------------------------------------ 2. presets + form
st.subheader("2. What happened?")
st.write("Try a ready-made situation:")
cols = st.columns(len(PRESETS))
for col, name in zip(cols, PRESETS):
    col.button(name, on_click=use_preset, args=(name,), use_container_width=True)

with st.form("crash"):
    st.markdown("**Road and surroundings**")
    a, b, c = st.columns(3)
    speed = a.selectbox("Speed limit here (km/h)", config.SPEED_KMH, key="speed_kmh")
    road_class = b.selectbox("Road", list(config.ROAD_CLASS), key="road_class")
    road_type = c.selectbox("Road layout", list(config.ROAD_TYPE), key="road_type")
    a, b, c = st.columns(3)
    urban = a.selectbox("Area", list(config.URBAN), key="urban")
    junction = b.checkbox("At a junction", key="junction")
    hour = c.slider("Hour of the day (filled from the clock)", 0, 23, key="hour")
    a, b, c = st.columns(3)
    light = a.selectbox("Light", list(config.LIGHT), key="light")
    weather = b.selectbox("Weather", list(config.WEATHER), key="weather")
    surface = c.selectbox("Road surface", list(config.SURFACE), key="surface")

    st.markdown("**Vehicles involved**")
    cs = st.columns(8)
    n_car = cs[0].number_input("Car / auto / taxi", 0, 20, key="n_car")
    n_two = cs[1].number_input("Two-wheeler", 0, 20, key="n_two")
    n_truck = cs[2].number_input("Truck", 0, 20, key="n_truck")
    n_bus = cs[3].number_input("Bus", 0, 20, key="n_bus")
    n_van = cs[4].number_input("Van", 0, 20, key="n_van")
    n_cycle = cs[5].number_input("Bicycle", 0, 20, key="n_cycle")
    n_escooter = cs[6].number_input("E-scooter", 0, 20, key="n_escooter")
    n_other = cs[7].number_input("Other", 0, 20, key="n_other")
    driver_age = st.number_input("Age of the driver / rider (0 = not known)", 0, 100, key="driver_age")

    st.markdown("**Who is hurt (tick what you know)**")
    cs = st.columns(5)
    ped = cs[0].checkbox("Pedestrian", key="ped")
    moto = cs[1].checkbox("Two-wheeler rider", key="moto")
    cyc = cs[2].checkbox("Cyclist", key="cyc")
    child = cs[3].checkbox("A child", key="child")
    n_cas = cs[4].number_input("People hurt", 1, 30, key="n_cas")
    casualty_age = st.number_input("Age of the person hurt (0 = not known)", 0, 100, key="casualty_age")

    with st.expander("Add a photo (optional, saved with the report, not used by the model)"):
        shot = st.camera_input("Take a photo")
        upload = st.file_uploader("...or upload one", type=["jpg", "jpeg", "png"])
    go = st.form_submit_button("Assess crash", type="primary", use_container_width=True)

# ------------------------------------------------------------------ 3. result
if go:
    inputs = dict(speed_kmh=speed, hour=hour, day_of_week=(now.weekday() + 1) % 7 + 1, month=now.month,
                  road_class=config.ROAD_CLASS[road_class], road_type=config.ROAD_TYPE[road_type],
                  junction=junction, urban=config.URBAN[urban], light=config.LIGHT[light],
                  weather=config.WEATHER[weather], surface=config.SURFACE[surface],
                  n_car=n_car, n_two=n_two, n_truck=n_truck, n_bus=n_bus, n_van=n_van, n_cycle=n_cycle,
                  n_escooter=n_escooter, n_other=n_other, ped=ped, moto=moto, cyc=cyc, child=child, n_cas=n_cas,
                  driver_age=driver_age, casualty_age=casualty_age)
    if n_car + n_two + n_truck + n_bus + n_van + n_cycle + n_escooter + n_other == 0:
        st.error("Please add at least one vehicle.")
        st.stop()

    res = P.predict(inputs, model=model_name)
    plan = rules.suggestion(res["level"])

    st.divider()
    st.subheader("3. Result")
    {"red": st.error, "orange": st.warning, "green": st.success}[plan["colour"]](f"### {plan['title']}")

    left, right = st.columns(2)
    with left:
        v = res["vs_average"]
        st.metric("Chance of a Fatal crash compared with an average crash",
                  f"{v:.1f} times" if v >= 1 else f"{v:.2f} times")
        st.caption(f"An average crash in the training data is Fatal {res['average_fatal'] * 100:.1f}% of the time.")
        st.markdown("**What pushed the risk**")
        if res["reasons"]:
            r = pd.DataFrame(res["reasons"])
            r["effect"] = r["effect"].map(lambda e: ("raises" if e > 0 else "lowers") +
                                          f" Fatal chance by {abs(e) * 100:.1f} points")
            st.table(r.rename(columns={"clue": "Clue", "effect": "Effect"}).set_index("Clue"))
        else:
            st.write("Nothing stands out: this looks like an ordinary crash.")
    with right:
        st.markdown("**Send**")
        for s in plan["send"]:
            st.write("- " + s)
        st.markdown("**Emergency numbers (India)**")
        st.table(pd.DataFrame(rules.numbers_for(res["level"]), columns=["Call", "For"]).set_index("Call"))

    with st.expander("Technical details: probabilities, Logistic Regression vs Gradient Boosting"):
        both = P.compare(inputs) if compare_models else {model_name: res}
        tab = pd.DataFrame({("Gradient Boosting" if m == "gb" else "Logistic Regression"): {
            k: f"{p * 100:.1f}%" for k, p in r_["probs"].items()} for m, r_ in both.items()})
        st.table(tab)
        st.caption("Percentages come from a UK-trained model and are not Indian crash rates.")
        if os.path.exists("data/reference_rates.csv"):
            st.markdown("**Real UK shares for some groups (2021-2025)**")
            st.dataframe(pd.read_csv("data/reference_rates.csv").rename(columns={
                "group": "Group", "crashes": "Crashes", "fatal_pct": "Fatal %", "serious_pct": "Serious %"}),
                hide_index=True)

    # ------------------------------------------------------------------ 4. hospitals
    st.subheader("4. Nearby hospitals")
    if lat is None:
        st.info("Give a location in step 1 to see nearby hospitals. Meanwhile call 108 (ambulance) or 112.")
    else:
        hs, source = find_hospitals(round(lat, 4), round(lon, 4), res["level"] != "LOW")
        st.caption(plan["hospital"] + "   |   " + source)
        points = [{"lat": lat, "lon": lon, "size": 80, "color": "#d62728"}] + \
                 [{"lat": h["lat"], "lon": h["lon"], "size": 50, "color": "#1f77b4"} for h in hs]
        st.map(pd.DataFrame(points), size="size", color="color")
        if hs:
            st.dataframe(pd.DataFrame([{"Hospital": h["name"], "Distance (km)": h["km"],
                                        "Emergency unit": "yes" if h["emergency"] else "not listed",
                                        "Phone": h["phone"] or "call 108 / 112"} for h in hs]), hide_index=True)
        else:
            st.warning("No hospital list available. Call 108 (ambulance) or 112.")
        st.markdown(f"[Open hospitals near this point in Google Maps]({hospitals.maps_link(lat, lon)})")

    # ------------------------------------------------------------------ save report
    os.makedirs(config.REPORT_DIR, exist_ok=True)
    stamp = now.strftime("%Y%m%d_%H%M%S")
    photo = shot or upload
    photo_file = None
    if photo is not None:
        photo_file = f"{stamp}.jpg"
        with open(os.path.join(config.REPORT_DIR, photo_file), "wb") as f:
            f.write(photo.getvalue())
    report = {"time": now.isoformat(timespec="seconds"), "lat": lat, "lon": lon, "place": place,
              "inputs": inputs, "level": res["level"], "probabilities": res["probs"],
              "model": res["model_info"]["model"], "photo": photo_file}
    with open(os.path.join(config.REPORT_DIR, f"{stamp}.json"), "w") as f:
        json.dump(report, f, indent=2)
    st.download_button("Download report (JSON)", json.dumps(report, indent=2), file_name=f"report_{stamp}.json")
    if photo_file:
        st.image(photo.getvalue(), caption="Photo attached to the report (for verification)", width=300)