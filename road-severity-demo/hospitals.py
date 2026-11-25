"""Nearby hospitals and place search, using free OpenStreetMap services (no API key needed).

- nearby(lat, lon): hospitals around a point, sorted by distance (needs internet)
- geocode(text):    turns a place name / address into (lat, lon, name)
- maps_link(lat, lon): Google Maps search for hospitals near the point (backup if the lookup fails)
"""
import math
import time
import requests

HEADERS = {"User-Agent": "RoadCrashSeverityDemo/1.0 (student project)"}
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
NOMINATIM = "https://nominatim.openstreetmap.org/search"
TIME_LIMIT = 20          # seconds: give up on the hospital lookup after this long


def km(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * math.asin(math.sqrt(a))


def _query(lat, lon, radius_m, deadline):
    q = (f'[out:json][timeout:10];'
         f'(nwr["amenity"="hospital"](around:{radius_m},{lat},{lon}););'
         f'out center tags 60;')
    for url in OVERPASS_URLS:                       # try the next server if one is busy
        left = deadline - time.time()
        if left < 2:
            break
        try:
            r = requests.post(url, data={"data": q}, headers=HEADERS, timeout=(4, min(12, left)))
            r.raise_for_status()
            return r.json().get("elements", [])
        except Exception:
            continue
    return None                                     # every server failed or the time ran out


def nearby(lat, lon, need_emergency=False, n=6):
    """returns (list of hospitals, message). Never takes longer than TIME_LIMIT seconds."""
    deadline = time.time() + TIME_LIMIT
    for radius in (10000, 30000):
        elements = _query(lat, lon, radius, deadline)
        if elements is None:
            return [], "Could not reach the hospital lookup (no internet or the server is busy)."
        seen, found = set(), []
        for e in elements:
            t = e.get("tags", {})
            la = e.get("lat") or e.get("center", {}).get("lat")
            lo = e.get("lon") or e.get("center", {}).get("lon")
            name = t.get("name:en") or t.get("name")
            if la is None or not name or name in seen:
                continue
            seen.add(name)
            found.append({"name": name, "lat": la, "lon": lo,
                          "emergency": t.get("emergency") == "yes",
                          "phone": t.get("phone") or t.get("contact:phone") or "",
                          "km": round(km(lat, lon, la, lo), 1)})
        if found:
            found.sort(key=lambda h: h["km"])
            if need_emergency:                      # hospitals with an emergency unit first
                found = [h for h in found if h["emergency"]] + [h for h in found if not h["emergency"]]
            return found[:n], f"OpenStreetMap, within {radius // 1000} km"
    return [], "No hospitals found within 30 km on OpenStreetMap."


def geocode(text):
    """place name or address -> (lat, lon, display name), or None if not found"""
    try:
        r = requests.get(NOMINATIM, params={"q": text, "format": "json", "limit": 1, "countrycodes": "in"},
                         headers=HEADERS, timeout=(4, 10))
        r.raise_for_status()
        res = r.json()
        if res:
            return float(res[0]["lat"]), float(res[0]["lon"]), res[0]["display_name"]
    except Exception:
        pass
    return None


def maps_link(lat, lon):
    return f"https://www.google.com/maps/search/hospital/@{lat},{lon},14z"