import streamlit as st
import pandas as pd
import plotly.express as px
import geopy
import requests.exceptions

from finder_func import SearchRequest, SearchResult
from map import get_resort_region
from api_connection import (
    LIFTRADAR_COUNTRIES,
    find_liftradar_resort,
    get_liftradar_resorts,
    load_css,
)
from text_func import country_flag

st.set_page_config(page_title="SkiSeeker · Resort Finder", page_icon="logo.png")

st.sidebar.markdown(f"<style>{load_css()}</style>", unsafe_allow_html=True)

st.sidebar.markdown(
    """
<div class="footer">
<a style='color: gray;' href='https://github.com/Ko2904/Group-Project-APAI/issues'>🪲 Report an issue</a>
</div>
""",
    unsafe_allow_html=True,
)

st.header("⚙️ Resort Finder", anchor="Home", divider="blue")

pd.options.mode.copy_on_write = True

if "address" not in st.session_state or st.session_state["address"] == "":
    st.session_state["address"] = "Lisbon, Portugal"
if "preset" not in st.session_state:
    st.session_state["preset"] = "Intermediate"
if "blue_slopes" not in st.session_state:
    st.session_state["blue_slopes"] = 20
if "red_slopes" not in st.session_state:
    st.session_state["red_slopes"] = 20
if "black_slopes" not in st.session_state:
    st.session_state["black_slopes"] = 10
if "total_slopes" not in st.session_state:
    st.session_state["total_slopes"] = 50


def update_skill_level():
    preset = st.session_state["preset"]
    if preset == "Beginner":
        st.session_state["blue_slopes"] = 40
        st.session_state["red_slopes"] = 10
        st.session_state["black_slopes"] = 0
        st.session_state["total_slopes"] = 50
    elif preset == "Intermediate":
        st.session_state["blue_slopes"] = 20
        st.session_state["red_slopes"] = 20
        st.session_state["black_slopes"] = 10
        st.session_state["total_slopes"] = 50
    elif preset == "Expert":
        st.session_state["blue_slopes"] = 10
        st.session_state["red_slopes"] = 30
        st.session_state["black_slopes"] = 10
        st.session_state["total_slopes"] = 50
    return


with st.container(
    border=True
):
    location = st.text_input(
        "🏡 Home location", autocomplete="street-address", key="address"
    )
    distance = st.slider("📍 Maximum distance (km)", 0, 1000, 200, 25)
    countries = st.multiselect(
        "🗺️ Countries",
        sorted(LIFTRADAR_COUNTRIES.values()),
        default=["Switzerland", "Austria", "Germany", "Italy", "France"],
        key="finder_european_countries",
    )
    cost = st.slider("💶 Maximum daily ticket price (€)", 0, 200, 100, 5)
    skill_level = st.selectbox(
        "⛷️ Experience level",
        ("Beginner", "Intermediate", "Expert"),
        on_change=update_skill_level,
        key="preset",
    )
    with st.expander(
        "Advanced settings"
    ):
        sc1, sc2 = st.columns(2)
        blue_slopes = sc1.slider(
            "🔵 Minimum blue run length (km)", 0, 200, step=5, key="blue_slopes"
        )
        red_slopes = sc1.slider(
            "🔴 Minimum red run length (km)", 0, 200, step=5, key="red_slopes"
        )
        black_slopes = sc2.slider(
            "⚫ Minimum black run length (km)", 0, 200, step=5, key="black_slopes"
        )
        total_slopes = sc2.slider(
            "⛷️ Minimum total run length (km)", 0, 500, step=5, key="total_slopes"
        )
        snowparks = st.checkbox("🏂 Snow parks")

    refresh = st.button("Search")

    if refresh:
        try:
            search = SearchRequest(
                location,
                distance,
                countries,
                cost,
                blue_slopes,
                red_slopes,
                black_slopes,
                total_slopes,
                snowparks,
            )
        except ValueError as e:
            if str(e) == "Invalid address":
                st.error("Invalid address")
            else:
                st.error(f"Error: {e}")
        except geopy.exc.GeocoderServiceError as e:
            st.error(f"The location service is unavailable right now. Please try again later. ({e})")
        except TypeError as e:
            if str(e) == "Invalid input type":
                st.error("Invalid input type")
            else:
                st.error(f"Error: {e}")
        except Exception as e:
            st.error(f"Error: {e}")
        else:
            df = SearchResult(search)
            try:
                liftradar_resorts = get_liftradar_resorts()
            except (requests.exceptions.RequestException, ValueError) as error:
                liftradar_resorts = []
                st.info(f"LiftRadar live status is unavailable ({type(error).__name__}).")

            resorts = df.head(10)

            info = st.empty()

            plot_data = {
                "Blue runs": resorts["Beginner slopes"].tolist(),
                "Red runs": resorts["Intermediate slopes"].tolist(),
                "Black runs": resorts["Difficult slopes"].tolist(),
            }

            plot_df = pd.DataFrame(plot_data, index=resorts["Resort"])

            fig = px.bar(
                plot_df,
                barmode="group",
                labels={
                    "value": "Run length (km)",
                    "variable": "Run difficulty",
                    "index": "Resort",
                },
                color_discrete_map={
                    "Blue runs": "dodgerblue",
                    "Red runs": "firebrick",
                    "Black runs": "black",
                },
            )

            fig.update_layout(
                title="Run lengths at selected resorts ⛷️",
                xaxis_title="Resorts",
                yaxis_title="Run length (km)",
                legend_title="Run difficulty",
            )

            st.plotly_chart(fig, use_container_width=True)

            for i in resorts.index:
                with st.spinner("Loading resort details..."):
                    resort = resorts.loc[i]
                    region_string = ""
                    region_data = {"region": "", "country": "", "country_code": ""}
                    try:
                        region_data = get_resort_region(
                            (resort["Latitude"], resort["Longitude"])
                        )
                    except (geopy.exc.GeocoderUnavailable, AttributeError) as e:
                        info.error(f"Geocoder unavailable ({e})", icon="⚠️")
                    else:
                        region_string = (
                            f"{country_flag(region_data['country_code'])} "
                            f"{region_data['country']}"
                        ).strip()
                    with st.expander(f"{resort['Resort']}, {resort['Country']}"):
                        live_resort = find_liftradar_resort(
                            str(resort["Resort"]),
                            str(resort["Country"]),
                            liftradar_resorts,
                            latitude=resort["Latitude"],
                            longitude=resort["Longitude"],
                        )
                        col_1, col_2 = st.columns((7, 3))
                        with col_1:
                            st.subheader(resort["Resort"])
                            if live_resort is not None:
                                live_key = f'{live_resort["country"]}/{live_resort["id"]}'
                                st.link_button(
                                    "🔴 Live status",
                                    url=f"/Live?resort={live_key}",
                                )
                        with col_2:
                            st.markdown(
                                f"<h3 class='resort-elevation'>({resort['Highest point']} m)</h3>",
                                unsafe_allow_html=True,
                            )
                        col1, col2, col3 = st.columns(3, gap="medium")
                        with col1:
                            if (
                                region_data["country_code"] != ""
                                and region_data["country"] != ""
                            ):
                                st.write(region_string)
                            st.write(
                                f"🔵 {str(resort['Beginner slopes'])} km of blue runs"
                            )
                            if resort["Snow cannons"] > 0:
                                st.write("❄️ Snowmaking ✅")
                            else:
                                st.write("❄️ Snowmaking ❌")
                        with col2:
                            st.write(f"💶 €{str(resort['Price'])} per day")
                            st.write(
                                f"🔴 {str(resort['Intermediate slopes'])} km of red runs"
                            )
                            if resort["Nightskiing"] == "Yes":
                                st.write("🌙 Night skiing ✅")
                            else:
                                st.write("🌙 Night skiing ❌")
                        with col3:
                            st.write(f"🚡 {str(resort['Total lifts'])} lifts in catalog")
                            if live_resort is not None:
                                if live_resort["status"] == "no_report":
                                    st.write("Live lift status: no current report")
                                else:
                                    lifts = live_resort.get("lifts") or {}
                                    st.write(
                                        f"🚡 {lifts.get('open', '—')} / "
                                        f"{lifts.get('total', '—')} lifts open (LiftRadar)"
                                    )
                            st.write(
                                f"⚫ {str(resort['Difficult slopes'])} km of black runs"
                            )
                            if resort["Snowparks"] == "Yes":
                                st.write("🏂 Snow parks ✅")
                            else:
                                st.write("🏂 Snow parks ❌")
