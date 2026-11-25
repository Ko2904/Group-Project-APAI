import streamlit as st
import folium
from streamlit_folium import folium_static
import geopy.distance
import requests.exceptions

from streamlit_grid import Grid
from map import get_user_location, get_resort_region
from api_connection import (
    MissingApiKeyError,
    LIFTRADAR_COUNTRIES,
    get_carto_raster_tile_url,
    get_liftradar_resort,
    get_liftradar_resorts,
    get_nearby_webcams,
    load_css,
)
from text_func import country_flag

st.session_state.update(st.session_state)

st.set_page_config(page_title="SlopeSeeker · Live", page_icon="logo.png")

st.sidebar.markdown(f'<style>{load_css()}</style>', unsafe_allow_html=True)

st.sidebar.markdown("""
<div class="footer">
<a style='color: gray;' href='https://github.com/Ko2904/Group-Project-APAI/issues'>🪲 Report an issue</a>
</div>
""", unsafe_allow_html=True)

if "address" not in st.session_state or st.session_state['address'] == "":
    st.session_state["address"] = "Lisbon, Portugal"

try:
    resort_index = get_liftradar_resorts()
except requests.exceptions.HTTPError as error:
    status_code = error.response.status_code if error.response is not None else "unknown"
    st.error(f"LiftRadar returned HTTP {status_code} for the resort index.")
    st.stop()
except (requests.exceptions.RequestException, ValueError) as error:
    st.error(f"Could not load the LiftRadar resort index ({type(error).__name__}).")
    st.stop()
if not resort_index:
    st.error("LiftRadar returned no resorts in the supported European countries.")
    st.stop()

resort_index.sort(key=lambda resort: (
    LIFTRADAR_COUNTRIES[resort["country"]].casefold(),
    resort["name"].casefold(),
))
resort_keys = [f'{resort["country"]}/{resort["id"]}' for resort in resort_index]
resorts_by_key = dict(zip(resort_keys, resort_index))
resort_labels = {
    key: (
        f'{resort["name"]} · {resort.get("region") + ", " if resort.get("region") else ""}'
        f'{LIFTRADAR_COUNTRIES[resort["country"]]}'
    )
    for key, resort in resorts_by_key.items()
}

requested_resort = st.query_params.get("resort")
if requested_resort not in resorts_by_key:
    old_slug = st.query_params.get("slug")
    if old_slug:
        requested_resort = next(
            (
                key for key, resort in resorts_by_key.items()
                if resort["id"] == old_slug
                or resort["id"].endswith(f"-{old_slug.casefold()}")
                or resort["name"].casefold().replace(" ", "-") == old_slug.casefold()
            ),
            None,
        )
default_index = resort_keys.index(requested_resort) if requested_resort in resorts_by_key else 0

location_input = st.text_input('🏡 Home location', autocomplete="street-address", key='address')
selected_resort_key = st.selectbox(
    '⛷️ Ski resort',
    options=resort_keys,
    index=default_index,
    format_func=resort_labels.__getitem__,
)
selected_resort = resorts_by_key[selected_resort_key]
resort_country, resort_id = selected_resort_key.split("/", maxsplit=1)

info = st.empty()
try:
    resort = get_liftradar_resort(resort_country, resort_id)
except requests.exceptions.HTTPError as error:
    status_code = error.response.status_code if error.response is not None else "unknown"
    st.error(f"LiftRadar returned HTTP {status_code} for this resort report.")
    st.stop()
except requests.exceptions.RequestException as error:
    st.error(f"Could not load the LiftRadar resort report ({type(error).__name__}).")
    st.stop()
except ValueError as error:
    st.error(str(error))
    st.stop()

resort_coordinates = None
location = resort.get("location")
if isinstance(location, dict):
    latitude = location.get("lat")
    longitude = location.get("lon")
    if isinstance(latitude, (int, float)) and isinstance(longitude, (int, float)):
        resort_coordinates = (float(latitude), float(longitude))
resort_display_name = resort["name"]

location_resort = resort_coordinates
try:
    location_user = get_user_location(location_input)
    if location_resort is None:
        region_data = {'region': '', 'country': '', 'country_code': ''}
    else:
        region_data = get_resort_region(location_resort)
except (geopy.exc.GeocoderServiceError, AttributeError) as e:
    location_user = (38.7223, -9.1393)
    region_data = {'region': 'N/A', 'country': 'N/A', 'country_code': 'UN'}
    info.error(f"Geocoder unavailable ({e})", icon='⚠️')

st.header(f"🏔️ {resort_display_name}", anchor="Resort", divider="blue")
st.sidebar.header("🔴 Live")
st.sidebar.write(f"<a style='color: gray;' href='#Resort'>🏔️ {resort_display_name}</a>", unsafe_allow_html=True)

with st.container():
    col1, col2 = st.columns((2, 3))
    country_label = f"{country_flag(region_data['country_code'])} {region_data['country']}".strip()
    if region_data['region'] != '':
        col1.markdown(f"""{region_data['region']},  
                      **{country_label}**""")
    else :
        col1.markdown(f"""**{country_label}**""")

    if location_user is not None and location_resort is not None:
        distance = round(geopy.distance.geodesic(location_resort, location_user).km, 1)
        col1.metric(label="Distance", value=f"{distance} km")

        m = folium.Map(location=location_resort, zoom_start=6, zoom_control=False, scrollWheelZoom=False, dragging=False)    	
        try:
            carto_tile_url = get_carto_raster_tile_url()
        except MissingApiKeyError:
            st.info("CARTO_API_KEY is missing; showing OpenStreetMap tiles instead.")
            folium.TileLayer("OpenStreetMap").add_to(m)
        else:
            folium.TileLayer(
                tiles=carto_tile_url,
                attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, &copy; <a href="https://carto.com/attributions/">CARTO</a>',
                subdomains="abcd",
            ).add_to(m)
        folium.Marker(location_user, tooltip='Home', icon=folium.Icon(color='gray', icon_color='#3c9df3')).add_to(m)
        folium.Marker(location_resort, tooltip=resort_display_name, icon=folium.Icon(color='gray', icon_color='#3c9df3')).add_to(m)
        folium.PolyLine(locations=(location_user, location_resort), weight=5, color='gray').add_to(m)

        with col2:
            folium_static(m, height=250, width=400)
    elif location_resort is None:
        info.warning("The map is unavailable because the resort location could not be determined.")
    else:
        info.error('Error: Home location could not be found', icon='⚠️')

st.header("🎿 Lifts", anchor="Lifts", divider="blue")
st.sidebar.write("<a style='color: gray;' href='#Lifts'>🎿 Lifts</a>", unsafe_allow_html=True)

st.caption("Lift status provided by [LiftRadar](https://liftradar.eu/); reports are updated about twice daily.")
if resort["status"] == "no_report":
    st.info("LiftRadar has no current status report for this resort.")
else:
    lift_counts = resort.get("lifts")
    if (
        isinstance(lift_counts, dict)
        and isinstance(lift_counts.get("open"), int)
        and isinstance(lift_counts.get("total"), int)
    ):
        st.metric("Open lifts", f'{lift_counts["open"]} / {lift_counts["total"]}')
    st.markdown(f'Resort status: **{resort["status"].replace("_", " ").title()}**')
report_time = resort.get("lifts_updated_at") or resort.get("fetched_at")
if report_time:
    st.caption(f"Report updated: {report_time}")
st.caption("LiftRadar provides open/total counts; individual lift names and statuses are not available in its API.")

st.header("❄️ Snow", anchor="Snow", divider="blue")
st.sidebar.write("<a style='color: gray;' href='#Snow'>❄️ Snow</a>", unsafe_allow_html=True)

with st.container():
    snow = resort.get("snow")
    if not isinstance(snow, dict):
        st.info("Snow conditions are currently unavailable for this resort.")
    else:
        last_snowfall = snow.get("last_snowfall")
        if last_snowfall:
            st.markdown(f"Last snowfall: **{last_snowfall}**")
        condition = snow.get("condition")
        if condition:
            st.caption(f"Reported condition: {condition}")

        def display_snow_value(field: str) -> str:
            value = snow.get(field)
            return f"{value} cm" if isinstance(value, (int, float)) else "Unavailable"

        s1, s2, s3 = st.columns(3)
        s1.metric(label="Mountain snow depth", value=display_snow_value("mountain_cm"))
        s2.metric(label="Valley snow depth", value=display_snow_value("valley_cm"))
        s3.metric(label="Fresh snow", value=display_snow_value("fresh_cm"))

        stations = snow.get("stations")
        if isinstance(stations, list) and stations:
            st.dataframe(
                [
                    {
                        "Station": station.get("name"),
                        "Elevation (m)": station.get("elevation_m"),
                        "Snow depth (cm)": station.get("depth_cm"),
                        "Fresh snow (cm)": station.get("fresh_cm"),
                        "Temperature (°C)": station.get("temperature_c"),
                    }
                    for station in stations
                    if isinstance(station, dict)
                ],
                use_container_width=True,
                hide_index=True,
            )

    st.caption("Snow conditions provided by [LiftRadar](https://liftradar.eu/).")
    source_details = resort.get("source_details")
    if isinstance(source_details, dict):
        source_links = [
            f"[{source['url']}]({source['url']})"
            for category in ("conditions", "resort_info")
            for source in source_details.get(category, [])
            if isinstance(source, dict)
            and source.get("attribution_required") is not False
            and isinstance(source.get("url"), str)
        ]
        if source_links:
            with st.expander("Resort data sources"):
                st.caption(" · ".join(source_links))

wp = st.empty()
if resort_coordinates is None:
    st.info("Webcams are unavailable because the resort location could not be determined.")
else:
    try:
        webcam_data = get_nearby_webcams(*resort_coordinates)
        webcam_images = []
        webcam_captions = []
        webcams = webcam_data.get("webcams") if isinstance(webcam_data, dict) else None
        if not isinstance(webcams, list):
            st.info("Windy returned an unexpected webcam response.")
        else:
            for webcam in webcams:
                if not isinstance(webcam, dict):
                    continue
                images = webcam.get("images")
                current_images = images.get("current") if isinstance(images, dict) else None
                preview = current_images.get("preview") if isinstance(current_images, dict) else None
                if not isinstance(preview, str) or not preview:
                    continue
                title = webcam.get("title")
                title = title if isinstance(title, str) else "Nearby webcam"
                location = webcam.get("location")
                city = location.get("city") if isinstance(location, dict) else None
                webcam_images.append(preview)
                webcam_captions.append(f"{title} · {city}" if city else title)

            if not webcam_images:
                st.info("No webcams found within 20 km of this resort.")
            else:
                grid = Grid(2, 3)
                grid.fill(webcam_images, method=st.image, caption=webcam_captions)
                wp.header("📸 Webcams", anchor="Webcams", divider="blue")
                st.sidebar.write("<a style='color: gray;' href='#Webcams'>📸 Webcams</a>", unsafe_allow_html=True)
    except MissingApiKeyError:
        st.info("X-WINDY-API-KEY is missing; webcams are unavailable.")
    except requests.exceptions.HTTPError as error:
        status_code = error.response.status_code if error.response is not None else "unknown"
        st.info(f"Windy rejected the webcam request (HTTP {status_code}).")
    except requests.exceptions.RequestException as error:
        st.info(f"Webcams could not be loaded ({type(error).__name__}).")
    except ValueError as error:
        st.info(str(error))
