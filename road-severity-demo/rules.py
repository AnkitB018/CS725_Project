"""Turns the model's risk level into a dispatch suggestion and emergency numbers (India)."""

NUMBERS = {
    "112": "National emergency number",
    "108": "Ambulance",
    "100": "Police",
    "101": "Fire",
    "1073": "Highway / road accident helpline",
}

LEVELS = {
    "HIGH": {
        "colour": "red",
        "title": "HIGH risk of a life-threatening crash",
        "send": ["Ambulance (advanced life support if available)", "Police", "Fire / rescue if a vehicle is trapped"],
        "hospital": "Nearest hospital with an emergency / trauma unit",
        "call": ["108", "100", "112", "101"],
    },
    "MEDIUM": {
        "colour": "orange",
        "title": "MEDIUM risk: serious injury possible",
        "send": ["Ambulance", "Police"],
        "hospital": "Nearest hospital with an emergency department",
        "call": ["108", "100", "112"],
    },
    "LOW": {
        "colour": "green",
        "title": "LOW risk: probably slight injuries",
        "send": ["Police", "Ambulance on standby if anyone is hurt"],
        "hospital": "Nearest hospital or clinic",
        "call": ["100", "108"],
    },
}

def suggestion(level):
    return LEVELS[level]

def numbers_for(level):
    return [(n, NUMBERS[n]) for n in LEVELS[level]["call"]]
