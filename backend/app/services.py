
import httpx
import time
from copy import deepcopy
from datetime import datetime
from collections import OrderedDict


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


# Cache configuration
GEOCODING_TTL = 3600
AIR_QUALITY_TTL = 300
MAX_CACHE_SIZE = 128

geocoding_cache = OrderedDict()
air_quality_cache = OrderedDict()


def get_cached(cache, key):
    entry = cache.get(key)

    if entry is None:
        return None

    expires_at, data = entry

    if time.monotonic() >= expires_at:
        cache.pop(key, None)
        return None

    cache.move_to_end(key)

    return deepcopy(data)


def set_cached(cache, key, data, ttl):
    cache[key] = (
        time.monotonic() + ttl,
        deepcopy(data)
    )

    cache.move_to_end(key)

    while len(cache) > MAX_CACHE_SIZE:
        cache.popitem(last=False)


def clear_cache():
    geocoding_cache.clear()
    air_quality_cache.clear()


# Optimized city search
async def geocode_city(name: str):

    name = name.strip()
    cache_key = name.casefold()

    if not name:
        raise ValueError("Enter a valid city name.")

    cached = get_cached(
        geocoding_cache,
        cache_key
    )

    if cached is not None:
        return cached

    async with httpx.AsyncClient(timeout=20) as client:

        response = await client.get(
            GEOCODING_URL,
            params={
                "name": name,
                "count": 5,
                "language": "en",
                "format": "json"
            }
        )

        response.raise_for_status()

        results = response.json().get("results") or []

    if not results:
        raise ValueError(
            f"No matching location found for '{name}'. "
            "Try another city."
        )

    locations = [
        {
            "name": item.get("name"),
            "admin1": item.get("admin1"),
            "country": item.get("country"),
            "latitude": item.get("latitude"),
            "longitude": item.get("longitude"),
            "timezone": item.get("timezone", "auto")
        }
        for item in results
    ]

    set_cached(
        geocoding_cache,
        cache_key,
        locations,
        GEOCODING_TTL
    )

    return locations


# Optimized air-quality API
async def get_air_quality(
    latitude: float,
    longitude: float,
    timezone_name: str = "auto"
):

    cache_key = (
        latitude,
        longitude,
        timezone_name or "auto"
    )

    cached = get_cached(
        air_quality_cache,
        cache_key
    )

    if cached is not None:
        return cached

    variables = [
        "us_aqi",
        "european_aqi",
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
        "ozone",
        "carbon_monoxide",
        "sulphur_dioxide"
    ]

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": ",".join(variables),
        "hourly": "us_aqi",
        "forecast_days": 2,
        "timezone": timezone_name or "auto"
    }

    async with httpx.AsyncClient(timeout=25) as client:

        response = await client.get(
            AIR_URL,
            params=params
        )

        response.raise_for_status()

        data = response.json()

    current = data.get("current") or {}
    hourly = data.get("hourly") or {}

    times = hourly.get("time") or []
    values = hourly.get("us_aqi") or []

    current_time = current.get("time")

    trend = []

    # Select upcoming forecast values
    for forecast_time, value in zip(times, values):

        if value is None:
            continue

        if current_time:
            try:
                if (
                    datetime.fromisoformat(forecast_time)
                    < datetime.fromisoformat(current_time)
                ):
                    continue
            except (ValueError, TypeError):
                continue

        trend.append({
            "time": forecast_time,
            "value": value
        })

        if len(trend) >= 12:
            break

    result = {
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": data.get("timezone"),
        "current_time": current_time,

        "readings": {
            key: current.get(key)
            for key in variables
        },

        "trend": trend,

        "source": (
            "Open-Meteo Air Quality API "
            "(CAMS forecast model)"
        ),

        "note": (
            "Regional model grid-cell forecast, "
            "not a street-level sensor measurement."
        ),

        "units": data.get("current_units", {})
    }

    set_cached(
        air_quality_cache,
        cache_key,
        result,
        AIR_QUALITY_TTL
    )

    return result


# AQI classification
def aqi_label(value):

    if value is None:
        return "Unavailable", "unknown"

    if value <= 50:
        return "Good", "good"

    if value <= 100:
        return "Moderate", "moderate"

    if value <= 150:
        return "Unhealthy for sensitive groups", "sensitive"

    if value <= 200:
        return "Unhealthy", "unhealthy"

    if value <= 300:
        return "Very unhealthy", "very"

    return "Hazardous", "hazardous"

