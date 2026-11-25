# Road Crash Severity Demo

Small demo of how the crash-severity model could be used in an emergency.
A bystander or dispatcher fills in a short form, the model estimates the risk (LOW / MEDIUM / HIGH),
and the app suggests who to send, shows emergency numbers (India) and nearby hospitals.

> The model is trained on UK crash records (STATS19 2021-2025) because no comparable Indian dataset was
> available. The results are a demonstration of the method, not medical advice.

## Run
```
pip install -r requirements.txt
streamlit run app.py
```
Hospitals are looked up live from OpenStreetMap. Without internet a small built-in list is used.

## Folder
| File | What it does |
|---|---|
| `app.py` | the screen (form, result, map) |
| `predict.py` | the only file that touches the model: `predict(inputs)` |
| `rules.py` | risk level -> who to send, emergency numbers |
| `hospitals.py` | nearby hospitals (OpenStreetMap, with fallback list) |
| `presets.py` | the demo buttons |
| `config.py` | default model, city list, dropdown options |
| `models/` | saved models (`gb_dispatch`, `gb_full`, `lr_dispatch`, `lr_full`) + a `.json` note for each |
| `data/reference_rates.csv` | real UK Fatal / Serious shares for some groups |
| `train/save_models.py` | trains and saves the models (same setup as the notebook) |
| `reports/` | reports and photos saved by the app |

## Change the model
Put the new `.joblib` file in `models/` (use `train/save_models.py` or the same bundle format) and set
`DEFAULT_MODEL` / `DEFAULT_MODE` in `config.py`. The app code does not change.

Two modes: **dispatch** uses only what is known when the call comes in (road, weather, vehicles); **full**
also uses who is hurt, which is only known after arrival.

## Retrain
```
python train/save_models.py path/to/clean_full_2021_2025.csv
```
