from datetime import datetime, timedelta, timezone
import math
import re
import unicodedata
from urllib.parse import quote, urlencode, urlsplit

import requests
import streamlit as st


class MissingApiKeyError(RuntimeError):
    """Raised when an API key required for a live service is not configured."""


LIFTRADAR_COUNTRIES = {
    "ad": "Andorra",
    "at": "Austria",
    "bg": "Bulgaria",
    "ch": "Switzerland",
    "cz": "Czech Republic",
    "de": "Germany",
    "es": "Spain",
    "fi": "Finland",
    "fr": "France",
    "it": "Italy",
    "no": "Norway",
    "pl": "Poland",
    "si": "Slovenia",
    "sk": "Slovakia",
}
LIFTRADAR_INDEX_URL = "https://liftradar.eu/json/index.json"
_WINDY_WEBCAMS_URL = "https://api.windy.com/webcams/api/v3/webcams"
session = requests.Session()


def _get_api_key(secret_name: str) -> str:
    if not st.secrets.load_if_toml_exists():
        raise MissingApiKeyError(secret_name)

    try:
        api_key = st.secrets[secret_name]
    except (FileNotFoundError, KeyError) as error:
        raise MissingApiKeyError(secret_name) from error

    if not api_key:
        raise MissingApiKeyError(secret_name)
    return api_key


def get_carto_raster_tile_url() -> str:
    api_key = _get_api_key("CARTO_API_KEY")
    key_parameter = urlencode({"key": api_key})
    return (
        "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?"
        f"{key_parameter}"
    )


@st.cache_data(ttl=3600, show_spinner="Loading European resort data...")
def get_liftradar_resorts() -> list[dict]:
    response = session.get(LIFTRADAR_INDEX_URL, timeout=20)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("resorts"), list):
        raise ValueError("LiftRadar returned an unexpected resort index.")

    resorts = payload["resorts"]
    if any(not isinstance(resort, dict) for resort in resorts):
        raise ValueError("LiftRadar returned an invalid resort entry.")
    supported_resorts = [
        resort for resort in resorts
        if resort.get("country") in LIFTRADAR_COUNTRIES
    ]
    if not supported_resorts:
        raise ValueError("LiftRadar returned no resorts in the supported European countries.")
    return supported_resorts


@st.cache_data(ttl=3600, show_spinner="Loading lift and snow report...")
def get_liftradar_resort(country: str, resort_id: str) -> dict:
    if country not in LIFTRADAR_COUNTRIES:
        raise ValueError("LiftRadar does not cover this European country.")
    response = session.get(
        f"https://liftradar.eu/json/{quote(country, safe='')}/{quote(resort_id, safe='')}.json",
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    required_fields = {"id", "country", "name", "status", "location", "lifts", "snow"}
    if not isinstance(payload, dict) or not required_fields.issubset(payload):
        raise ValueError("LiftRadar returned an unexpected resort report.")
    if payload["country"] != country or payload["id"] != resort_id:
        raise ValueError("LiftRadar returned a report for a different resort.")
    return payload


def normalize_resort_name(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_value.casefold())


# Words too generic to identify a resort when comparing names.
_GENERIC_NAME_WORDS = {
    "glacier", "gletscher", "resort", "skigebiet", "arena", "valley", "saint",
    "sankt", "mont", "monte", "valle", "grand", "grande", "alpe", "alpes",
}
# Maximum distance between catalog and LiftRadar coordinates for a fallback match.
_MAX_MATCH_DISTANCE_KM = 10.0


def _name_words(value: str) -> set[str]:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return {
        word for word in re.findall(r"[a-z]{4,}", ascii_value.casefold())
        if word not in _GENERIC_NAME_WORDS
    }


def _names_share_word(first: str, second: str) -> bool:
    """True if the names share a distinctive word (e.g. "Stubai" / "Stubaier")."""
    return any(
        a.startswith(b[:5]) or b.startswith(a[:5])
        for a in _name_words(first)
        for b in _name_words(second)
    )


def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def find_liftradar_resort(
    resort_name: str,
    country_name: str,
    resorts: list[dict],
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict | None:
    """Find the LiftRadar resort for a catalog resort.

    Uses an exact (normalized) name match first. If that fails and coordinates
    are given, falls back to the nearest LiftRadar resort in the same country
    within 10 km whose name shares a distinctive word with the catalog name.
    """
    country_code = next(
        (
            code for code, name in LIFTRADAR_COUNTRIES.items()
            if name == country_name
        ),
        None,
    )
    if country_code is None:
        return None

    country_resorts = [
        resort for resort in resorts
        if resort.get("country") == country_code and isinstance(resort.get("name"), str)
    ]
    normalized_name = normalize_resort_name(resort_name)
    exact_match = next(
        (
            resort for resort in country_resorts
            if normalize_resort_name(resort["name"]) == normalized_name
        ),
        None,
    )
    if exact_match is not None or latitude is None or longitude is None:
        return exact_match

    best_match, best_distance = None, _MAX_MATCH_DISTANCE_KM
    for resort in country_resorts:
        location = resort.get("location")
        if not isinstance(location, dict):
            continue
        resort_lat, resort_lon = location.get("lat"), location.get("lon")
        if not isinstance(resort_lat, (int, float)) or not isinstance(resort_lon, (int, float)):
            continue
        distance = _distance_km(float(latitude), float(longitude), resort_lat, resort_lon)
        if distance <= best_distance and _names_share_word(resort_name, resort["name"]):
            best_match, best_distance = resort, distance
    return best_match


@st.cache_data(ttl=480, show_spinner="Loading nearby webcams...")
def get_nearby_webcams(latitude: float, longitude: float) -> dict:
    response = session.get(
        _WINDY_WEBCAMS_URL,
        headers={"X-WINDY-API-KEY": _get_api_key("X-WINDY-API-KEY")},
        params={
            "nearby": f"{latitude},{longitude},20",
            "limit": 6,
            "include": "images,location,player",
            "lang": "en",
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Windy returned an unexpected webcam response.")
    return payload


def get_windy_live_player_url(webcam: dict) -> str | None:
    player = webcam.get("player")
    live_url = player.get("live") if isinstance(player, dict) else None
    if not isinstance(live_url, str):
        return None

    parsed_url = urlsplit(live_url)
    if (
        parsed_url.scheme != "https"
        or parsed_url.netloc != "webcams.windy.com"
        or not parsed_url.path.startswith("/webcams/public/embed/player/")
    ):
        return None
    return live_url


@st.cache_data(ttl=1800, show_spinner="Comparing current modeled snow...")
def get_open_meteo_snow_conditions_batch(
    locations: tuple[tuple[str, float, float], ...],
) -> dict[str, dict]:
    snow_conditions = {}
    for offset in range(0, len(locations), 100):
        batch = locations[offset:offset + 100]
        response = session.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": ",".join(f"{latitude:.5f}" for _, latitude, _ in batch),
                "longitude": ",".join(f"{longitude:.5f}" for _, _, longitude in batch),
                "hourly": "snowfall,snow_depth",
                "past_days": 7,
                "forecast_days": 1,
                "timezone": "UTC",
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list) or len(data) != len(batch):
            raise ValueError("Open-Meteo returned an unexpected multi-location response.")
        for (resort_id, _, _), resort_data in zip(batch, data):
            snow_conditions[resort_id] = _parse_open_meteo_snow_data(resort_data)
    return snow_conditions


def _parse_open_meteo_snow_data(data: object) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("hourly"), dict):
        raise ValueError("Open-Meteo returned unexpected hourly snow data.")
    hourly = data["hourly"]
    times = hourly.get("time")
    snowfall = hourly.get("snowfall")
    snow_depth = hourly.get("snow_depth")
    if not isinstance(times, list) or not isinstance(snowfall, list) or not isinstance(snow_depth, list):
        raise ValueError("Open-Meteo returned incomplete hourly snow data.")
    if not (len(times) == len(snowfall) == len(snow_depth)):
        raise ValueError("Open-Meteo returned mismatched hourly snow data.")

    now = datetime.now(timezone.utc)
    history = []
    for timestamp, snowfall_value, depth_value in zip(times, snowfall, snow_depth):
        parsed_timestamp = datetime.fromisoformat(timestamp)
        if parsed_timestamp.tzinfo is None:
            parsed_timestamp = parsed_timestamp.replace(tzinfo=timezone.utc)
        else:
            parsed_timestamp = parsed_timestamp.astimezone(timezone.utc)
        if parsed_timestamp <= now:
            history.append((parsed_timestamp, snowfall_value, depth_value))

    latest_depth = next(
        (depth for _, _, depth in reversed(history) if depth is not None),
        None,
    )
    last_24_hours = now - timedelta(hours=24)
    snowfall_24h = sum(
        float(amount)
        for timestamp, amount, _ in history
        if timestamp > last_24_hours and amount is not None
    )
    last_snowfall = next(
        (
            timestamp.date().isoformat()
            for timestamp, amount, _ in reversed(history)
            if amount is not None and float(amount) > 0
        ),
        None,
    )
    elevation = data.get("elevation")
    return {
        "snow_depth_cm": round(float(latest_depth) * 100, 1) if latest_depth is not None else None,
        "snowfall_24h_cm": round(snowfall_24h, 1),
        "last_snowfall_date": last_snowfall,
        "model_elevation_m": round(float(elevation)) if elevation is not None else None,
    }


@st.cache_data
def load_css() -> str:
    with open("global.css", encoding="utf-8") as file:
        return file.read()
