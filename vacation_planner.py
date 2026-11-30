from dataclasses import dataclass
import re

import geopy.distance
import pandas as pd
import requests
import streamlit as st

from api_connection import (
    LIFTRADAR_COUNTRIES,
    find_liftradar_resort,
    normalize_resort_name,
)

_NUMERIC_COLUMNS = (
    "Price",
    "Total slopes",
    "Total lifts",
    "Latitude",
    "Longitude",
)
_OSM_USER_AGENT = (
    "SkiSeeker/1.0 "
    "(+https://github.com/Ko2904/Group-Project-APAI; "
    "contact: https://github.com/Ko2904/Group-Project-APAI/issues)"
)
_OVERPASS_URL = "https://overpass.private.coffee/api/interpreter"


@dataclass(frozen=True)
class PlannerCriteria:
    countries: tuple[str, ...]
    snowpark: bool
    big_resort: bool
    min_total_lifts: int | None
    min_open_lifts: int | None
    min_snow_depth_cm: float | None
    max_price_eur: float | None
    max_distance_km: float | None
    min_total_slopes_km: float | None
    rank_by_snow: bool
    result_count: int


@st.cache_data(ttl=86400, show_spinner="Loading resort data...")
def load_resort_catalog() -> pd.DataFrame:
    resorts = pd.read_csv("data/resort_database_edited.csv")
    resorts["Resort"] = resorts["Resort"].astype(str).str.replace(r"\?", "", regex=True)
    for column in _NUMERIC_COLUMNS:
        resorts[column] = pd.to_numeric(resorts[column], errors="coerce")
    return resorts[resorts["Country"].isin(LIFTRADAR_COUNTRIES.values())].copy()


def get_resort_catalog_entry(resort_name: str, country: str) -> dict | None:
    catalog = load_resort_catalog()
    matching_resorts = catalog.loc[
        catalog["Country"].eq(country)
        & catalog["Resort"].map(normalize_resort_name).eq(normalize_resort_name(resort_name))
    ]
    if len(matching_resorts) != 1:
        return None
    return matching_resorts.iloc[0].to_dict()


def parse_planner_query(query: str, available_countries: tuple[str, ...]) -> PlannerCriteria:
    normalized_query = query.casefold()
    country_aliases = {
        "usa": "United States",
        "u.s.": "United States",
        "us": "United States",
        "uk": "United Kingdom",
        "czechia": "Czech Republic",
    }
    countries = []
    for alias, country in country_aliases.items():
        if re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", normalized_query):
            countries.append(country)
    for country in sorted(available_countries, key=len, reverse=True):
        if re.search(rf"(?<!\w){re.escape(country.casefold())}(?!\w)", normalized_query):
            countries.append(country)

    snowpark = bool(re.search(r"\bsnow\s*parks?\b", normalized_query))
    big_resort = bool(re.search(r"\b(big|large|major)\s+(?:ski\s+)?resorts?\b", normalized_query))
    open_lift_request = bool(
        re.search(
            r"\b(?:open|currently open|running|operating)\s+(?:ski\s+)?lifts?\b"
            r"|\blifts?\s+(?:open|running|operating)\b",
            normalized_query,
        )
    )
    open_lift_match = re.search(
        r"\b(?:at least|minimum(?: of)?|min\.?)\s*(\d+)\s+"
        r"(?:currently\s+)?open\s+lifts?\b"
        r"|\b(\d+)\s+(?:currently\s+)?open\s+lifts?\b"
        r"|\b(?:at least|minimum(?: of)?|min\.?)\s*(\d+)\s+lifts?\s+(?:are\s+)?open\b"
        r"|\b(\d+)\s+lifts?\s+(?:are\s+)?open\b",
        normalized_query,
    )

    lift_match = re.search(
        r"\b(?:at least|minimum(?: of)?|min\.?)\s*(\d+)\s*(?:total\s*)?lifts?\b",
        normalized_query,
    )
    if lift_match is None and not open_lift_request:
        lift_match = re.search(r"\b(\d+)\s*(?:\+\s*)?(?:total\s*)?lifts?\b", normalized_query)

    snow_query = re.sub(r"\bsnow\s*parks?\b", " ", normalized_query)
    rank_by_snow = bool(re.search(r"\b(snow|snowfall|powder)\b", snow_query))
    snow_match = None
    if rank_by_snow:
        snow_match = re.search(
            r"\b(?:at least|minimum(?: of)?|min\.?|over|more than|above)\s*"
            r"(\d+(?:[.,]\d+)?)\s*cm\b",
            normalized_query,
        )

    price_match = None
    if re.search(r"\b(price|ticket|budget|euros?|eur)\b|€", normalized_query):
        price_match = re.search(
            r"\b(?:under|below|max(?:imum)?|up to|less than|budget(?: of)?)\s*"
            r"€?\s*(\d+(?:[.,]\d+)?)\b|€\s*(\d+(?:[.,]\d+)?)",
            normalized_query,
        )

    distance_match = re.search(
        r"\b(?:within|under|below|max(?:imum)?|up to)\s*"
        r"(\d+(?:[.,]\d+)?)\s*km\b",
        normalized_query,
    )
    slopes_match = re.search(
        r"\b(?:at least|minimum(?: of)?|min\.?)\s*(\d+(?:[.,]\d+)?)\s*"
        r"km\s*(?:of\s*)?(?:runs|slopes)\b",
        normalized_query,
    )
    count_match = re.search(
        r"\btop\s+(\d+)\b"
        r"|\b(?:show|give|list|recommend)\s+(?:me\s+)?(\d+)\b"
        r"|\b(\d+)\s+(?:resorts|options|recommendations)\b",
        normalized_query,
    )
    requested_count = next((group for group in count_match.groups() if group), None) if count_match else None
    result_count = min(max(int(requested_count), 1), 50) if requested_count else 5

    def parsed_number(match: re.Match[str] | None) -> float | None:
        if match is None:
            return None
        value = next((group for group in match.groups() if group), None)
        return float(value.replace(",", ".")) if value else None

    return PlannerCriteria(
        countries=tuple(dict.fromkeys(countries)),
        snowpark=snowpark,
        big_resort=big_resort,
        min_total_lifts=int(lift_match.group(1)) if lift_match else None,
        min_open_lifts=(
            int(next(group for group in open_lift_match.groups() if group))
            if open_lift_match
            else 1 if open_lift_request else None
        ),
        min_snow_depth_cm=parsed_number(snow_match),
        max_price_eur=parsed_number(price_match),
        max_distance_km=parsed_number(distance_match),
        min_total_slopes_km=parsed_number(slopes_match),
        rank_by_snow=rank_by_snow,
        result_count=result_count,
    )


def enrich_with_liftradar_lifts(
    resorts: pd.DataFrame,
    liftradar_resorts: list[dict],
) -> pd.DataFrame:
    enriched = resorts.copy()
    live_open_counts = []
    live_total_counts = []
    live_statuses = []
    live_keys = []
    for _, row in enriched.iterrows():
        live_resort = find_liftradar_resort(
            str(row["Resort"]),
            str(row["Country"]),
            liftradar_resorts,
            latitude=row.get("Latitude"),
            longitude=row.get("Longitude"),
        )
        lifts =live_resort.get("lifts") if live_resort else None
        reported = (
            live_resort is not None
            and live_resort.get("status") != "no_report"
            and isinstance(lifts, dict)
        )
        live_open_counts.append(lifts.get("open") if reported else None)
        live_total_counts.append(lifts.get("total") if reported else None)
        live_statuses.append(live_resort.get("status") if live_resort else None)
        live_keys.append(
            f'{live_resort["country"]}/{live_resort["id"]}'
            if live_resort
            else None
        )
    enriched["Open lifts (LiftRadar)"] = live_open_counts
    enriched["Total lifts (LiftRadar)"] = live_total_counts
    enriched["LiftRadar status"] = live_statuses
    enriched["LiftRadar resort"] = live_keys
    return enriched


def filter_resorts(
    resorts: pd.DataFrame,
    criteria: PlannerCriteria,
    origin_coordinates: tuple[float, float] | None,
) -> pd.DataFrame:
    matches = resorts.copy()
    if criteria.countries:
        matches = matches[matches["Country"].isin(criteria.countries)]
    if criteria.snowpark:
        matches = matches[matches["Snowparks"].astype(str).str.casefold() == "yes"]
    if criteria.min_total_lifts is not None:
        matches = matches[matches["Total lifts"] >= criteria.min_total_lifts]
    if criteria.min_open_lifts is not None:
        if "Open lifts (LiftRadar)" not in matches:
            raise ValueError("LiftRadar counts must be loaded before filtering by open lifts.")
        matches = matches[
            matches["Open lifts (LiftRadar)"] >= criteria.min_open_lifts
        ]
    if criteria.max_price_eur is not None:
        matches = matches[matches["Price"] <= criteria.max_price_eur]
    if criteria.min_total_slopes_km is not None:
        matches = matches[matches["Total slopes"] >= criteria.min_total_slopes_km]

    if origin_coordinates is not None:
        matches["Distance (km)"] = [
            round(
                geopy.distance.geodesic(
                    origin_coordinates,
                    (row["Latitude"], row["Longitude"]),
                ).km,
                1,
            )
            for _, row in matches.iterrows()
        ]
        if criteria.max_distance_km is not None:
            matches = matches[matches["Distance (km)"] <= criteria.max_distance_km]
    return matches


def rank_resorts(
    resorts: pd.DataFrame,
    criteria: PlannerCriteria,
    snow_conditions: dict[str, dict] | None = None,
) -> pd.DataFrame:
    ranked = resorts.copy()
    if snow_conditions is not None:
        ranked["Snow depth (cm)"] = ranked["ID"].astype(str).map(
            lambda resort_id: snow_conditions.get(resort_id, {}).get("snow_depth_cm")
        )
        ranked["Snowfall · 24h (cm)"] = ranked["ID"].astype(str).map(
            lambda resort_id: snow_conditions.get(resort_id, {}).get("snowfall_24h_cm")
        )
        if criteria.min_snow_depth_cm is not None:
            ranked = ranked[ranked["Snow depth (cm)"] >= criteria.min_snow_depth_cm]

    if criteria.rank_by_snow and snow_conditions is not None:
        sort_columns = ["Snow depth (cm)", "Total lifts", "Distance (km)"]
        ascending = [False, False, True]
    elif criteria.big_resort:
        sort_columns = ["Total slopes", "Total lifts"]
        ascending = [False, False]
    elif criteria.min_open_lifts is not None:
        sort_columns = ["Open lifts (LiftRadar)", "Total lifts (LiftRadar)", "Total slopes"]
        ascending = [False, False, False]
    elif criteria.min_total_lifts is not None:
        sort_columns = ["Total lifts", "Total slopes"]
        ascending = [False, False]
    elif "Distance (km)" in ranked.columns:
        sort_columns = ["Distance (km)", "Total lifts"]
        ascending = [True, False]
    else:
        sort_columns = ["Total lifts", "Total slopes"]
        ascending = [False, False]

    available_sort_columns = [column for column in sort_columns if column in ranked.columns]
    available_ascending = ascending[:len(available_sort_columns)]
    return ranked.sort_values(
        by=available_sort_columns,
        ascending=available_ascending,
        na_position="last",
    ).head(criteria.result_count)


def _overpass_elements(coordinates: tuple[tuple[float, float], ...]) -> list[dict]:
    selectors = []
    for latitude, longitude in coordinates:
        point = f"{latitude:.5f},{longitude:.5f}"
        selectors.append(f'nwr(around:150000,{point})["aeroway"="aerodrome"];')
        selectors.append(f'nwr(around:30000,{point})["railway"~"^(station|halt)$"];')
    query = "[out:json][timeout:25];\n(\n" + "\n".join(selectors) + "\n);\nout center tags;"
    response = requests.post(
        _OVERPASS_URL,
        data={"data": query},
        headers={"User-Agent": _OSM_USER_AGENT},
        timeout=40,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("elements"), list):
        raise ValueError("OpenStreetMap returned an unexpected transport response.")
    return [element for element in payload["elements"] if isinstance(element, dict)]


@st.cache_data(ttl=86400, show_spinner=False)
def _cached_overpass_elements(
    coordinates: tuple[tuple[float, float], ...],
) -> list[dict]:
    return _overpass_elements(coordinates)


def _element_coordinates(element: dict) -> tuple[float, float] | None:
    center = element.get("center")
    latitude = element.get("lat")
    longitude = element.get("lon")
    if isinstance(center, dict):
        latitude = center.get("lat", latitude)
        longitude = center.get("lon", longitude)
    if latitude is None or longitude is None:
        return None
    try:
        return float(latitude), float(longitude)
    except (TypeError, ValueError):
        return None


def _nearest_transport(
    elements: list[dict],
    origin: tuple[float, float],
    is_airport: bool,
) -> dict | None:
    nearest = None
    radius_km = 150 if is_airport else 30
    for element in elements:
        tags = element.get("tags")
        if not isinstance(tags, dict):
            continue
        if is_airport and tags.get("aeroway") != "aerodrome":
            continue
        if not is_airport and tags.get("railway") not in {"station", "halt"}:
            continue

        coordinates = _element_coordinates(element)
        if coordinates is None:
            continue
        distance_km = geopy.distance.geodesic(origin, coordinates).km
        if distance_km > radius_km:
            continue

        code = tags.get("iata") or tags.get("icao")
        name = tags.get("name") or tags.get("official_name") or code
        if not name:
            continue
        city = tags.get("addr:city") or tags.get("addr:town") or tags.get("addr:village")
        candidate = {
            "name": str(name),
            "city": str(city) if city else None,
            "code": str(code) if code else None,
            "distance_km": round(distance_km, 1),
        }
        if nearest is None or candidate["distance_km"] < nearest["distance_km"]:
            nearest = candidate
    return nearest


def get_nearby_transport(
    points: tuple[tuple[str, float, float], ...],
) -> dict[str, dict]:
    transport = {}
    for offset in range(0, len(points), 10):
        batch = points[offset:offset + 10]
        coordinates = tuple(
            dict.fromkeys((round(latitude, 5), round(longitude, 5)) for _, latitude, longitude in batch)
        )
        elements = _cached_overpass_elements(coordinates)
        for point_id, latitude, longitude in batch:
            origin = (latitude, longitude)
            transport[point_id] = {
                "airport": _nearest_transport(elements, origin, is_airport=True),
                "station": _nearest_transport(elements, origin, is_airport=False),
            }
    return transport


def travel_advice(
    distance_km: float,
    departure_options: dict,
    resort_options: dict,
) -> str:
    if distance_km < 300:
        suggestion = "Driving is likely the simplest option; consider rail if the stations below are connected."
    elif distance_km < 800:
        suggestion = "Compare driving with rail; the available data cannot verify connections or schedules."
    else:
        origin_airport = departure_options.get("airport")
        destination_airport = resort_options.get("airport")
        if origin_airport and destination_airport:
            suggestion = (
                f"At this distance, consider flying from {origin_airport['name']} "
                f"to {destination_airport['name']}, if commercial service is available."
            )
        else:
            suggestion = (
                "At this distance, compare flights to nearby mapped airports with rail or driving; "
                "flight availability is not verified."
            )

    details = []
    for options in (departure_options, resort_options):
        airport = options.get("airport")
        station = options.get("station")
        if airport:
            airport_name = airport["name"]
            if airport.get("city"):
                airport_name += f", {airport['city']}"
            details.append(
                f"nearest mapped airport: {airport_name} (~{airport['distance_km']} km)"
            )
        if station:
            details.append(
                f"nearest mapped rail station: {station['name']} (~{station['distance_km']} km)"
            )
    suffix = " ".join(details)
    return f"{suggestion} {suffix}".strip()
