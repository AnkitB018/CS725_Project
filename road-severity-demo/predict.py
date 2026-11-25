"""The only file that touches the model.

    result = predict(inputs, model="gb", mode="dispatch")

`inputs` is a plain dictionary of answers from the form (see INPUT_DEFAULTS).
The model files in models/ hold everything needed (encoding, scaler, model, cut-off).
To swap the model: replace the files in models/ (or change config.py). Nothing else changes.
"""
import json
import os
import joblib
import numpy as np
import pandas as pd
import config

_cache = {}

INPUT_DEFAULTS = dict(
    speed_kmh=50, hour=12, day_of_week=2, month=6,
    road_class=6, road_type=6, junction=False, urban=1, light=1, weather=1, surface=1,
    n_vehicles=None,
    n_car=1, n_two=0, n_truck=0, n_bus=0, n_van=0, n_cycle=0, n_escooter=0, n_other=0,
    ped=False, moto=False, cyc=False, child=False, n_cas=1,
    driver_age=0, casualty_age=0,          # 0 = not known -> a typical age is used
)

def load(model, mode):
    key = f"{model}_{mode}"
    if key not in _cache:
        _cache[key] = joblib.load(os.path.join(config.MODEL_DIR, key + ".joblib"))
    return _cache[key]

def available():
    return sorted(f[:-7] for f in os.listdir(config.MODEL_DIR) if f.endswith(".joblib"))

def _mph_bucket(kmh):
    mph = kmh / 1.609
    return min([20, 30, 40, 50, 60, 70], key=lambda b: abs(b - mph))

def raw_row(x):
    """answers from the form -> one row with the original (UK) column names"""
    n_veh = x["n_vehicles"] or (x["n_car"] + x["n_two"] + x["n_truck"] + x["n_bus"] + x["n_van"] +
                                x["n_cycle"] + x["n_escooter"] + x["n_other"])
    return {
        "number_of_vehicles": max(n_veh, 1), "number_of_casualties": x["n_cas"],
        "speed_limit": _mph_bucket(x["speed_kmh"]), "hour": x["hour"], "month": x["month"], "day_of_week": x["day_of_week"],
        "first_road_class": x["road_class"], "road_type": x["road_type"],
        "junction_detail": 13 if x["junction"] else 0, "junction_control": 4 if x["junction"] else -1,
        "second_road_class": 6 if x["junction"] else -1, "pedestrian_crossing": 0,
        "light_conditions": x["light"], "weather_conditions": x["weather"], "road_surface_conditions": x["surface"],
        "carriageway_hazards": 0, "urban_or_rural_area": x["urban"],
        "trunk_road_flag": 1 if x["road_class"] in (1, 2, 3) else 2,
        "n_pedal_cycle": x["n_cycle"], "n_motorcycle": x["n_two"], "n_car_taxi": x["n_car"], "n_van": x["n_van"],
        "n_goods_vehicle": x["n_truck"], "n_bus": x["n_bus"], "n_escooter": x["n_escooter"], "n_other_vehicle": x["n_other"],
        "youngest_driver_age": x["driver_age"] or 37, "oldest_driver_age": x["driver_age"] or 37,
        "n_pedestrian_casualties": int(x["ped"]), "n_cyclist_casualties": int(x["cyc"]),
        "n_motorcyclist_casualties": int(x["moto"]), "n_escooter_casualties": 0,
        "n_child_casualties": int(x["child"]),
        "youngest_casualty_age": x["casualty_age"] or (8 if x["child"] else 38),
        "oldest_casualty_age": x["casualty_age"] or 38,
    }

def _matrix(bundle, rows):
    df = pd.DataFrame(rows)
    for c in bundle["code_cols"]:
        df[c] = df[c].astype(int)
    X = pd.get_dummies(df[bundle["raw_cols"]], columns=bundle["code_cols"], dtype=int)
    X = X.reindex(columns=bundle["columns"], fill_value=0).astype("float32")
    return bundle["scaler"].transform(X).astype("float32") if bundle["scaler"] is not None else X

def _probs(bundle, rows):
    return bundle["model"].predict_proba(_matrix(bundle, rows))

# what each clue is reset to when we ask "what if this clue were not there?"
RESET = {
    "speed": {"speed_limit": 30}, "road type": {"road_type": 6}, "road class": {"first_road_class": 6},
    "junction": {"junction_detail": 0, "junction_control": -1, "second_road_class": -1},
    "urban / rural": {"urban_or_rural_area": 1}, "light": {"light_conditions": 1},
    "weather": {"weather_conditions": 1}, "road surface": {"road_surface_conditions": 1},
    "two-wheeler in the crash": {"n_motorcycle": 0}, "truck in the crash": {"n_goods_vehicle": 0},
    "bus in the crash": {"n_bus": 0}, "van in the crash": {"n_van": 0},
    "bicycle in the crash": {"n_pedal_cycle": 0}, "e-scooter in the crash": {"n_escooter": 0},
    "pedestrian hurt": {"n_pedestrian_casualties": 0}, "two-wheeler rider hurt": {"n_motorcyclist_casualties": 0},
    "cyclist hurt": {"n_cyclist_casualties": 0}, "child hurt": {"n_child_casualties": 0},
    "number of people hurt": {"number_of_casualties": 1},
    "age of the person hurt": {"youngest_casualty_age": 38, "oldest_casualty_age": 38},
    "driver age": {"youngest_driver_age": 37, "oldest_driver_age": 37},
}

def predict(inputs, model=None, mode=None):
    model, mode = model or config.DEFAULT_MODEL, mode or config.DEFAULT_MODE
    x = {**INPUT_DEFAULTS, **inputs}
    bundle = load(model, mode)
    base = raw_row(x)
    p = _probs(bundle, [base])[0]
    wf, ws = bundle["cutoff"]
    label = int((p * [wf, ws, 1]).argmax())                 # 0 Fatal, 1 Serious, 2 Slight
    level = ["HIGH", "MEDIUM", "LOW"][label]

    # reasons: reset one clue at a time and see how much the Fatal chance drops
    names, rows = [], []
    for name, change in RESET.items():
        if any(base[k] != v for k, v in change.items()):
            names.append(name); rows.append({**base, **change})
    reasons = []
    if rows:
        q = _probs(bundle, rows)[:, 0]
        reasons = sorted(({"clue": n, "effect": float(p[0] - qq)} for n, qq in zip(names, q)),
                         key=lambda r: -abs(r["effect"]))
        reasons = [r for r in reasons if abs(r["effect"]) > 0.0005][:5]

    avg = bundle["avg_fatal"]
    return {"probs": {"Fatal": float(p[0]), "Serious": float(p[1]), "Slight": float(p[2])},
            "level": level, "vs_average": float(p[0] / avg), "average_fatal": avg,
            "reasons": reasons, "model_info": bundle["info"]}

def compare(inputs, mode=None):
    """both models side by side (for the demo)"""
    return {m: predict(inputs, model=m, mode=mode) for m in ("lr", "gb")}
