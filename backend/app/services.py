import httpx

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

async def geocode_city(name: str):
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(GEOCODING_URL, params={"name": name, "count": 5, "language": "en", "format": "json"})
        r.raise_for_status()
        results = r.json().get("results") or []
    if not results:
        raise ValueError(f"No matching location found for '{name}'. Try another city.")
    return [{"name": x.get("name"), "admin1": x.get("admin1"), "country": x.get("country"),
             "latitude": x.get("latitude"), "longitude": x.get("longitude"),
             "timezone": x.get("timezone", "auto")} for x in results]

async def get_air_quality(latitude: float, longitude: float, timezone_name: str = "auto"):
    variables = ["us_aqi", "european_aqi", "pm2_5", "pm10", "nitrogen_dioxide", "ozone", "carbon_monoxide", "sulphur_dioxide"]
    params = {"latitude": latitude, "longitude": longitude, "current": ",".join(variables),
              "hourly": ",".join(variables), "forecast_days": 2, "timezone": timezone_name or "auto"}
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.get(AIR_URL, params=params)
        r.raise_for_status()
        data = r.json()
    current = data.get("current") or {}
    hourly = data.get("hourly") or {}
    trend = []
    for i, t in enumerate(hourly.get("time", [])[:12]):
        vals = hourly.get("us_aqi", [])
        if i < len(vals) and vals[i] is not None:
            trend.append({"time": t, "value": vals[i]})
    return {"latitude": data.get("latitude"), "longitude": data.get("longitude"),
            "timezone": data.get("timezone"), "current_time": current.get("time"),
            "readings": {k: current.get(k) for k in variables}, "trend": trend,
            "source": "Open-Meteo Air Quality API (CAMS forecast model)",
            "note": "Regional model grid-cell forecast, not a street-level sensor measurement.",
            "units": data.get("current_units", {})}

def aqi_label(value):
    if value is None: return "Unavailable", "unknown"
    if value <= 50: return "Good", "good"
    if value <= 100: return "Moderate", "moderate"
    if value <= 150: return "Unhealthy for sensitive groups", "sensitive"
    if value <= 200: return "Unhealthy", "unhealthy"
    if value <= 300: return "Very unhealthy", "very"
    return "Hazardous", "hazardous"
