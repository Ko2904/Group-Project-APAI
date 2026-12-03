import geopy.exc
import pandas as pd
import requests
import streamlit as st

from api_connection import (
    find_liftradar_resort,
    get_liftradar_resorts,
    get_open_meteo_snow_conditions_batch,
    load_css,
)
from map import get_user_location
from rate_limit import MAX_DEPARTURE_CHARS, MAX_QUERY_CHARS, check_planner_request
from vacation_planner import (
    enrich_with_liftradar_lifts,
    filter_resorts,
    get_nearby_transport,
    load_resort_catalog,
    parse_planner_query,
    rank_resorts,
    travel_advice,
)

st.set_page_config(page_title="SkiSeeker · Vacation Planner", page_icon="logo.png")
st.sidebar.markdown(f"<style>{load_css()}</style>", unsafe_allow_html=True)
st.sidebar.markdown(
    """
<div class="footer">
<a style='color: gray;' href='https://github.com/Ko2904/Group-Project-APAI/issues'>🪲 Report an issue</a>
</div>
""",
    unsafe_allow_html=True,
)

st.header("💬 Vacation Planner", divider="blue")
st.caption(
    "A data-grounded assistant for LiftRadar-covered European resorts. It uses resort-catalog data, "
    "LiftRadar open-lift reports, Open-Meteo snow estimates, and nearby OpenStreetMap transport features; "
    "it does not use an external LLM."
)
departure_location = st.text_input(
    "Where are you travelling from?",
    value=st.session_state.get("address") or "Lisbon, Portugal",
    key="planner_departure_location",
    max_chars=MAX_DEPARTURE_CHARS,
)
st.caption(
    "Try: “I want a large resort in Austria with a snowpark and the most current snow; show me 8.” "
    "You can also ask for a ticket budget, minimum run length, open-lift count, or maximum distance."
)


LIVE_BUTTONS_PER_ROW = 2


def render_message(message: dict, message_index: int) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("table"):
            st.dataframe(
                pd.DataFrame(message["table"]),
                use_container_width=True,
                hide_index=True,
            )
        live_links = message.get("live_links", [])
        if live_links:
            st.caption("Open the live lift and snow report:")
            for row_start in range(0, len(live_links), LIVE_BUTTONS_PER_ROW):
                columns = st.columns(LIVE_BUTTONS_PER_ROW)
                for offset, link in enumerate(live_links[row_start:row_start + LIVE_BUTTONS_PER_ROW]):
                    with columns[offset]:
                        st.link_button(
                            f"🔴 {link['resort']}",
                            url=f"/Live?resort={link['key']}",
                            key=f"planner-live-{message_index}-{row_start + offset}",
                            use_container_width=True,
                            wrap=True,
                        )
        for travel in message.get("travel", []):
            st.markdown(f"**{travel['resort']}** — {travel['advice']}")
        if message.get("attribution"):
            st.caption(message["attribution"])


def make_plan(query: str, departure: str) -> dict:
    catalog = load_resort_catalog()
    countries = tuple(sorted(catalog["Country"].dropna().astype(str).unique()))
    criteria = parse_planner_query(query, countries)
    notes = []

    if criteria.min_open_lifts is not None:
        try:
            catalog = enrich_with_liftradar_lifts(catalog, get_liftradar_resorts())
        except requests.exceptions.HTTPError as error:
            status_code = error.response.status_code if error.response is not None else "unknown"
            return {
                "role": "assistant",
                "content": (
                    "I couldn't verify the requested open-lift count because LiftRadar "
                    f"returned HTTP {status_code}. Please try again later."
                ),
            }
        except (requests.exceptions.RequestException, ValueError) as error:
            return {
                "role": "assistant",
                "content": (
                    "I couldn't verify the requested open-lift count because LiftRadar "
                    f"is unavailable ({type(error).__name__}). Please try again later."
                ),
            }

    origin_coordinates = None
    if departure.strip():
        try:
            origin_coordinates = get_user_location(departure.strip())
        except geopy.exc.GeocoderServiceError:
            notes.append(f"Could not geocode the departure location “{departure}”; travel distances are unavailable.")
        if origin_coordinates is None and not notes:
            notes.append(f"Could not find the departure location “{departure}”; travel distances are unavailable.")
    elif criteria.max_distance_km is not None:
        notes.append("The distance filter was skipped because no departure location was provided.")

    matches = filter_resorts(catalog, criteria, origin_coordinates)
    if matches.empty:
        if criteria.min_open_lifts is not None:
            content = (
                "I couldn't find a resort with a matching current LiftRadar report "
                "that meets the open-lift requirement."
            )
        else:
            content = "I couldn't find resorts matching those catalog filters. Try removing a restriction or choosing another country."
        if notes:
            content += "\n\n" + "\n\n".join(f"Note: {note}" for note in notes)
        return {
            "role": "assistant",
            "content": content,
        }

    snow_conditions = None
    if criteria.rank_by_snow:
        locations = tuple(
            (
                str(row["ID"]),
                float(row["Latitude"]),
                float(row["Longitude"]),
            )
            for _, row in matches.iterrows()
        )
        try:
            snow_conditions = get_open_meteo_snow_conditions_batch(locations)
            if not any(
                condition.get("snow_depth_cm") is not None
                for condition in snow_conditions.values()
            ):
                snow_conditions = None
                notes.append(
                    "Open-Meteo returned no usable snow-depth values, so current snow could not be compared."
                )
        except (requests.exceptions.RequestException, TypeError, ValueError) as error:
            notes.append(
                f"Could not compare current Open-Meteo snow estimates ({type(error).__name__})."
            )

    ranked = rank_resorts(matches, criteria, snow_conditions)
    if criteria.min_open_lifts is not None:
        notes.append(
            "Current open-lift counts are from LiftRadar. Resorts without a reported "
            "LiftRadar count were excluded from this search."
        )
    elif criteria.min_total_lifts is not None:
        notes.append("The requested lift minimum uses static total lift counts from the resort catalog.")
    if criteria.big_resort:
        notes.append("Large resorts are ranked by total run length, then static total lift count.")
    if criteria.rank_by_snow:
        if snow_conditions is not None:
            notes.append("Snow ranking uses modeled snow depth at each resort's catalog coordinates.")
        else:
            notes.append("Without current snow values, resorts are ranked by the remaining available criteria.")
        if criteria.min_snow_depth_cm is not None and snow_conditions is None:
            notes.append("The minimum snow-depth requirement could not be verified.")
    if not criteria.countries:
        notes.append(
            "No supported country was recognized, so the search included all countries currently covered by LiftRadar."
        )
    if criteria.max_distance_km is not None and origin_coordinates is None:
        notes.append("The maximum-distance filter could not be applied without a resolved departure location.")

    if ranked.empty:
        content = "No resorts met all the selected filters."
        if notes:
            content += "\n\n" + "\n\n".join(f"Note: {note}" for note in notes)
        return {
            "role": "assistant",
            "content": content,
        }

    if origin_coordinates is not None and "Distance (km)" in ranked.columns:
        points = [("departure", *origin_coordinates)]
        points.extend(
            (
                str(row["ID"]),
                float(row["Latitude"]),
                float(row["Longitude"]),
            )
            for _, row in ranked.iterrows()
        )
        try:
            transport = get_nearby_transport(tuple(points))
        except (requests.exceptions.RequestException, TypeError, ValueError) as error:
            transport = {}
            notes.append(
                f"Nearby airport/station lookup failed ({type(error).__name__}); travel advice uses distance only."
            )
    else:
        transport = {}

    travel = []
    if origin_coordinates is not None and "Distance (km)" in ranked.columns:
        departure_options = transport.get("departure", {})
        for _, row in ranked.iterrows():
            resort_options = transport.get(str(row["ID"]), {})
            travel.append(
                {
                    "resort": row["Resort"],
                    "advice": travel_advice(
                        float(row["Distance (km)"]),
                        departure_options,
                        resort_options,
                    ),
                }
            )

    try:
        liftradar_resorts = get_liftradar_resorts()
    except (requests.exceptions.RequestException, ValueError):
        liftradar_resorts = []
    live_links = []
    for _, row in ranked.iterrows():
        live_resort = find_liftradar_resort(
            str(row["Resort"]),
            str(row["Country"]),
            liftradar_resorts,
            latitude=row.get("Latitude"),
            longitude=row.get("Longitude"),
        )
        if live_resort is not None:
            live_links.append(
                {
                    "resort": str(row["Resort"]),
                    "key": f'{live_resort["country"]}/{live_resort["id"]}',
                }
            )

    if criteria.rank_by_snow and snow_conditions is not None:
        ranking_description = "ranked by current modeled snow depth"
    elif criteria.min_open_lifts is not None:
        ranking_description = "ranked by current open lifts reported by LiftRadar"
    elif criteria.big_resort:
        ranking_description = "ranked by resort size"
    elif origin_coordinates is not None:
        ranking_description = "ranked by distance from your departure location"
    else:
        ranking_description = "ranked by catalog lift count and run length"
    content = f"Here are the top {len(ranked)} matches, {ranking_description}."
    if len(ranked) == criteria.result_count and criteria.result_count == 50:
        content += " I show at most 50 results per request."
    if notes:
        content += "\n\n" + "\n\n".join(f"Note: {note}" for note in notes)

    display_columns = {
        "Resort": "Resort",
        "Country": "Country",
        "Price": "Ticket €/day",
        "Total slopes": "Runs (km)",
        "Total lifts": "Total lifts (catalog)",
        "Snowparks": "Snowpark",
        "Open lifts (LiftRadar)": "Open lifts · LiftRadar",
        "Distance (km)": "Straight-line distance (km)",
        "Snow depth (cm)": "Model snow depth (cm)",
        "Snowfall · 24h (cm)": "Model snowfall · 24h (cm)",
    }
    columns = [column for column in display_columns if column in ranked.columns]
    display = ranked[columns].rename(columns=display_columns)
    display = display.astype(object).where(pd.notna(display), None)
    attribution = (
        "Nearby airport and rail-station data © OpenStreetMap contributors. "
        "Distances are approximate straight-line distances; routes, schedules, and commercial service are not verified."
        if transport
        else None
    )
    return {
        "role": "assistant",
        "content": content,
        "table": display.to_dict(orient="records"),
        "live_links": live_links,
        "travel": travel,
        "attribution": attribution,
    }


if "vacation_planner_messages" not in st.session_state:
    st.session_state["vacation_planner_messages"] = [
        {
            "role": "assistant",
            "content": (
                "Tell me where you want to ski and what matters most. I’ll return five resorts by default; "
                "ask for a larger number if you want more."
            ),
        }
    ]

for index, saved_message in enumerate(st.session_state["vacation_planner_messages"]):
    render_message(saved_message, index)

prompt = st.chat_input("Describe your ski vacation", max_chars=MAX_QUERY_CHARS)
if prompt:
    user_message = {"role": "user", "content": prompt}
    st.session_state["vacation_planner_messages"].append(user_message)
    # max_chars is only enforced in the browser, so lengths are re-checked server-side here.
    refusal = check_planner_request(prompt, departure_location)
    if refusal is not None:
        response_message = {"role": "assistant", "content": refusal}
    else:
        with st.spinner("Finding resorts and travel options..."):
            response_message = make_plan(prompt, departure_location)
    st.session_state["vacation_planner_messages"].append(response_message)
    message_count = len(st.session_state["vacation_planner_messages"])
    render_message(user_message, message_count - 2)
    render_message(response_message, message_count - 1)
