"""Settings. To use a different model, change the names below (files live in models/)."""

DEFAULT_MODEL = "gb"          # "gb" = Gradient Boosting (best), "lr" = Logistic Regression
DEFAULT_MODE = "full"         # model files are named <model>_<mode>.joblib; the app uses the "full" models

MODEL_DIR = "models"
REPORT_DIR = "reports"

# cities offered in "Pick a city" (no city is selected by default)
CITIES = {
    "Agra": (27.1767, 78.0081),
    "Ahmedabad": (23.0225, 72.5714),
    "Bengaluru": (12.9716, 77.5946),
    "Bhopal": (23.2599, 77.4126),
    "Chandigarh": (30.7333, 76.7794),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Guwahati": (26.1445, 91.7362),
    "Hyderabad": (17.3850, 78.4867),
    "Jaipur": (26.9124, 75.7873),
    "Kanpur": (26.4499, 80.3319),
    "Kolkata": (22.5726, 88.3639),
    "Lucknow": (26.8467, 80.9462),
    "Mumbai": (19.0760, 72.8777),
    "Patna": (25.5941, 85.1376),
    "Pune": (18.5204, 73.8567),
}

# dropdown options: label -> value the model understands (UK STATS19 codes)
ROAD_CLASS = {"Expressway / motorway": 1, "National highway": 3, "State highway": 4,
              "District / main road": 5, "City or local street": 6}
ROAD_TYPE = {"Single carriageway (one road, two directions)": 6, "Dual carriageway (divided road)": 3,
             "Roundabout": 1, "One-way street": 2, "Slip road / ramp": 7, "Not sure": 9}
LIGHT = {"Daylight": 1, "Dark - street lights on": 4, "Dark - street lights off": 5,
         "Dark - no street lights": 6, "Not sure": -1}
WEATHER = {"Clear": 1, "Raining": 2, "Heavy wind, clear": 4, "Raining and windy": 5,
           "Fog or mist": 7, "Other": 8, "Not sure": -1}
SURFACE = {"Dry": 1, "Wet": 2, "Flooded": 5, "Not sure": -1}
URBAN = {"City / town": 1, "Rural / highway outside town": 2}
SPEED_KMH = [20, 30, 40, 50, 60, 80, 100, 120]