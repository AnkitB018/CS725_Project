"""Train the models used by the app and save them in models/.

Same setup as the notebook: train 2021-2023, choose the cut-off on 2024, test on 2025.
Run from the app folder:  python train/save_models.py path/to/clean_full_2021_2025.csv
(The data file is made by CS725_Clean_Data.ipynb + CS725_Merge_Vehicle_Casualty.ipynb.)
"""
import json
import os
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, average_precision_score
from sklearn.preprocessing import StandardScaler

# best Gradient Boosting settings found in the notebook
GB_PARAMS = {"learning_rate": 0.1, "max_leaf_nodes": 15, "min_samples_leaf": 100, "l2_regularization": 10, "max_features": 0.3}

number_cols = ["number_of_vehicles", "number_of_casualties", "speed_limit", "hour", "month", "day_of_week"]
code_cols = ["first_road_class", "road_type", "junction_detail", "junction_control", "second_road_class",
             "pedestrian_crossing", "light_conditions", "weather_conditions", "road_surface_conditions",
             "carriageway_hazards", "urban_or_rural_area", "trunk_road_flag"]
vehicle_cols = ["n_pedal_cycle", "n_motorcycle", "n_car_taxi", "n_van", "n_goods_vehicle", "n_bus", "n_escooter",
                "n_other_vehicle", "youngest_driver_age", "oldest_driver_age"]
casualty_cols = ["n_pedestrian_casualties", "n_cyclist_casualties", "n_motorcyclist_casualties",
                 "n_escooter_casualties", "n_child_casualties", "youngest_casualty_age", "oldest_casualty_age"]

SETS = {
    # known when the call comes in: no casualty clues and no number of casualties
    "dispatch": [c for c in number_cols if c != "number_of_casualties"] + code_cols + vehicle_cols,
    # after the first responder has seen the scene
    "full": number_cols + code_cols + vehicle_cols + casualty_cols,
}

def tune_cutoff(p, y):
    best_score, best_w = -1, (1, 1)
    for wf in [1, 2, 3, 5, 8, 12, 16, 24, 32, 48, 64, 96, 128]:
        for ws in [1, 1.25, 1.5, 2, 2.5, 3, 4, 5]:
            s = f1_score(y, (p * [wf, ws, 1]).argmax(axis=1), average="macro")
            if s > best_score:
                best_score, best_w = s, (wf, ws)
    return best_w

def main(path):
    df = pd.read_csv(path, low_memory=False)
    y = (df["severity_code"] - 1).values
    tr, va, te = (df["collision_year"] <= 2023).values, (df["collision_year"] == 2024).values, (df["collision_year"] == 2025).values
    os.makedirs("models", exist_ok=True); os.makedirs("data", exist_ok=True)

    for mode, cols in SETS.items():
        X = pd.get_dummies(df[cols], columns=[c for c in cols if c in code_cols], dtype=int).astype("float32")
        scaler = StandardScaler().fit(X[tr])
        for kind in ("gb", "lr"):
            if kind == "gb":
                model, fit_in = HistGradientBoostingClassifier(max_iter=1000, early_stopping=True, n_iter_no_change=20,
                                                               random_state=42, **GB_PARAMS), lambda M: M
                sc = None
            else:
                model, sc = LogisticRegression(max_iter=500), scaler
            f = (lambda M: sc.transform(M).astype("float32")) if sc is not None else (lambda M: M)
            model.fit(f(X[tr]), y[tr])
            w = tune_cutoff(model.predict_proba(f(X[va])), y[va])
            p = model.predict_proba(f(X[te]))
            info = {"model": "Gradient Boosting" if kind == "gb" else "Logistic Regression", "mode": mode,
                    "trained_on": "UK STATS19 2021-2023", "cutoff_chosen_on": "2024", "tested_on": "2025",
                    "test_macro_f1": round(f1_score(y[te], (p * [w[0], w[1], 1]).argmax(axis=1), average="macro"), 3),
                    "test_ap_fatal": round(average_precision_score(y[te] == 0, p[:, 0]), 3),
                    "test_ap_serious": round(average_precision_score(y[te] == 1, p[:, 1]), 3),
                    "clues": cols, "settings": GB_PARAMS if kind == "gb" else {"max_iter": 500}}
            bundle = {"model": model, "scaler": sc, "columns": list(X.columns), "raw_cols": cols,
                      "code_cols": [c for c in cols if c in code_cols], "cutoff": w,
                      "avg_fatal": float((y[tr] == 0).mean()), "info": info}
            joblib.dump(bundle, f"models/{kind}_{mode}.joblib", compress=3)
            json.dump({k: v for k, v in info.items()} | {"cutoff_weights": list(w)}, open(f"models/{kind}_{mode}.json", "w"), indent=2)
            print(kind, mode, info["test_macro_f1"], info["test_ap_fatal"], w, flush=True)

    # real Fatal / Serious share for some groups (all years), shown next to the model's answer
    groups = {"all crashes": df["n_car_taxi"] >= 0,
              "pedestrian hurt": df["n_pedestrian_casualties"] > 0,
              "pedestrian hurt + fast road (50+ mph)": (df["n_pedestrian_casualties"] > 0) & (df["speed_limit"] >= 50),
              "motorcyclist hurt": df["n_motorcyclist_casualties"] > 0,
              "truck in the crash": df["n_goods_vehicle"] > 0,
              "cyclist hurt": df["n_cyclist_casualties"] > 0,
              "fast road (50+ mph)": df["speed_limit"] >= 50, "slow road (30 mph or less)": df["speed_limit"] <= 30}
    rows = [{"group": k, "crashes": int(m.sum()), "fatal_pct": round((df.loc[m, "severity_code"] == 1).mean() * 100, 2),
             "serious_pct": round((df.loc[m, "severity_code"] == 2).mean() * 100, 2)} for k, m in groups.items()]
    pd.DataFrame(rows).to_csv("data/reference_rates.csv", index=False)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../clean_data/clean_full_2021_2025.csv")
