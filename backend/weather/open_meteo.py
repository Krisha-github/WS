import requests

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def _clamp01(value: float) -> float:
    return min(1.0, max(0.0, value))


def score_weather_for_resources(
    min_temp_c: float,
    total_rain_mm: float,
    cold_mild_c: float = 20.0,
    cold_severe_c: float = 5.0,
    rain_severe_mm: float = 50.0,
) -> dict[str, float]:
    # Linear normalization into [0, 1]
    cold_score = _clamp01((cold_mild_c - min_temp_c) / (cold_mild_c - cold_severe_c))
    rain_score = _clamp01(total_rain_mm / rain_severe_mm)
    return {
        "blankets": round(cold_score, 4),
        "warm_clothes": round(cold_score, 4),
        "tarpaulin_sheets": round(rain_score, 4),
    }


def fetch_48h_weather(lat: float, lon: float) -> dict:
    resp = requests.get(
        OPEN_METEO_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,precipitation",
            "forecast_hours": 48,
            "timezone": "Asia/Kolkata",
        },
        timeout=10,
    )
    resp.raise_for_status()
    hourly = resp.json().get("hourly", {})
    temps = [t for t in hourly.get("temperature_2m", []) if t is not None]
    rains = [r for r in hourly.get("precipitation", []) if r is not None]

    min_temp = min(temps) if temps else 20.0
    total_rain = sum(rains) if rains else 0.0
    max_rain_intensity = max(rains) if rains else 0.0

    scores = score_weather_for_resources(min_temp, total_rain)
    max_score = max(scores.values())
    if max_score >= 0.7:
        alert_level = "HIGH"
    elif max_score >= 0.4:
        alert_level = "MEDIUM"
    else:
        alert_level = "LOW"

    return {
        "min_temp_c": round(min_temp, 2),
        "total_rain_mm": round(total_rain, 2),
        "max_rain_intensity_mm_hr": round(max_rain_intensity, 2),
        "window_hours": 48,
        "scores": scores,
        "alert_level": alert_level,
    }
