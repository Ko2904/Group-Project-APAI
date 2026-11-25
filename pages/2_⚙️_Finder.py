# Libraries importieren
import streamlit as st
import pandas as pd
import plotly.express as px
import geopy

# Eigene Funktionen importieren
from finder_func import SearchRequest, SearchResult
from country_list import countries_for_language
from map import get_resort_region
from api_connection import load_css

st.session_state.update(
    st.session_state
)  # Workaround um session_state zwischen den Seiten zu behalten
st.set_page_config(page_title="SlopeSeeker · Finder", page_icon="logo.png")

# Änderung des Standard Streamlit CSS um Hyperlinks zu verändern und den Header zu verstecken
st.sidebar.html(f"<style>{load_css()}</style>")

# Bug-Report Link im Sidebar-Footer
st.sidebar.markdown(
    """
<div class="footer">
<a style='color: gray;' href='https://github.com/Jul79/SlopeSeeker/issues'>🪲 Bug melden</a>
</div>
""",
    unsafe_allow_html=True,
)

st.header("⚙️ Finder", anchor="Start", divider="blue")

# pd CoW wie empfohlen auf True setzen
pd.options.mode.copy_on_write = True

# Initialisierung der session_state Variablen
if "address" not in st.session_state or st.session_state["address"] == "":
    st.session_state["address"] = "Dufourstrasse 50, 9000 St. Gallen, Schweiz"
if "preset" not in st.session_state:
    st.session_state["preset"] = "Fortgeschritten"
if "blue_slopes" not in st.session_state:
    st.session_state["blue_slopes"] = 20
if "red_slopes" not in st.session_state:
    st.session_state["red_slopes"] = 20
if "black_slopes" not in st.session_state:
    st.session_state["black_slopes"] = 10
if "total_slopes" not in st.session_state:
    st.session_state["total_slopes"] = 50


# Voreingestellte Pistenlängen nach Erfahrungs-Preset
def update_skill_level():
    preset = st.session_state["preset"]
    if preset == "Anfänger":
        # Verändern der Input-Elemente über session_state
        st.session_state["blue_slopes"] = 40
        st.session_state["red_slopes"] = 10
        st.session_state["black_slopes"] = 0
        st.session_state["total_slopes"] = 50
    elif preset == "Fortgeschritten":
        st.session_state["blue_slopes"] = 20
        st.session_state["red_slopes"] = 20
        st.session_state["black_slopes"] = 10
        st.session_state["total_slopes"] = 50
    elif preset == "Experte":
        st.session_state["blue_slopes"] = 10
        st.session_state["red_slopes"] = 30
        st.session_state["black_slopes"] = 10
        st.session_state["total_slopes"] = 50
    return


# Input Container für die Suchparameter
with st.container(
    border=True
):  # Anstatt von st.form, aufgrund der refresh Funktion des st.sliders durch st.session_state
    location = st.text_input(
        ":house_with_garden: Wohnort", autocomplete="street-address", key="address"
    )
    distance = st.slider(":round_pushpin: Maximale Entfernung", 0, 1000, 200, 25)
    countries_list = dict(countries_for_language("de"))
    countries = st.multiselect(
        ":world_map: Länder",
        list(countries_list.values()),
        default=["Schweiz", "Österreich", "Deutschland", "Italien", "Frankreich"],
    )
    cost = st.slider(":euro: Maximaler Preis für eine Tageskarte", 0, 200, 100, 5)
    # Möglichkeit zur Nutzung eines Presets
    skill_level = st.selectbox(
        ":skier: Erfahrung",
        ("Anfänger", "Fortgeschritten", "Experte"),
        on_change=update_skill_level,
        key="preset",
    )
    with st.expander(
        "Erweiterte Einstellungen"
    ):  # Möglichkeit zu erweiterten Einstellungen (alternativ zu skill_level Presets)
        sc1, sc2 = st.columns(2)
        blue_slopes = sc1.slider(
            ":large_blue_circle: Blaue Pisten", 0, 200, step=5, key="blue_slopes"
        )
        red_slopes = sc1.slider(
            ":red_circle: Rote Pisten", 0, 200, step=5, key="red_slopes"
        )
        black_slopes = sc2.slider(
            ":black_circle: Schwarze Pisten", 0, 200, step=5, key="black_slopes"
        )
        total_slopes = sc2.slider(
            ":skier: Gesamte Pisten", 0, 500, step=5, key="total_slopes"
        )
        snowparks = st.checkbox(":snowboarder: Snowparks")

    # Startet die Suche
    refresh = st.button("Suchen")

    if refresh:
        try:
            # Suchparameter auf Fehler prüfen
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
            # Fehler im Falle von ungültigen Adresseingaben
            if e == "Ungültige Adresse":
                st.error("Ungültige Adresse")
            else:
                st.error(f"Fehler: {e}")
        except TypeError as e:
            # Fehler, wenn Falsche Datentypen überliefert wurden
            if e == "Falscher Datentyp":
                st.error("Falscher Datentyp")
            else:
                st.error(f"Fehler: {e}")
        except Exception as e:
            st.error(f"Fehler: {e}")
        else:
            # Verarbeitung der Suchanfrage (siehe finder_func.py)
            df = SearchResult(search)

            # Auswahl der nächsten 10 Skigebiete
            resorts = df.head(10)

            info = st.empty()

            # Präperieren der Daten für px-Grafik
            plot_data = {
                "Blaue Pisten": resorts["Beginner slopes"].tolist(),
                "Rote Pisten": resorts["Intermediate slopes"].tolist(),
                "Schwarze Pisten": resorts["Difficult slopes"].tolist(),
            }

            plot_df = pd.DataFrame(plot_data, index=resorts["Resort"])

            # Plot über die Pistenlängen der 10 ausgewählten Skigebiete
            fig = px.bar(
                plot_df,
                barmode="group",
                labels={
                    "value": "Anzahl Pisten",
                    "variable": "Pistentypen",
                    "index": "Skigebiet",
                },
                color_discrete_map={
                    "Blaue Pisten": "dodgerblue",
                    "Rote Pisten": "firebrick",
                    "Schwarze Pisten": "black",
                },
            )

            # Beschriftungen für die Grafik
            fig.update_layout(
                title="Pistenlängen der ausgewählten Skigebiete ⛷️",
                xaxis_title="Skigebiete",
                yaxis_title="Pisten [km]",
                legend_title="Pistentyp",
            )

            st.plotly_chart(fig, use_container_width=True)

            for i in resorts.index:
                with st.spinner("Abrufen der Daten"):
                    resort = resorts.loc[i]
                    region_string = ""
                    try:
                        # Abruf von Region und Land des Skigebiets
                        region_data = get_resort_region(
                            (resort["Latitude"], resort["Longitude"])
                        )
                    except (geopy.exc.GeocoderUnavailable, AttributeError) as e:
                        info.error(f"Fehler: Geocoder nicht verfügbar ({e})", icon="⚠️")
                    else:
                        region_string = f":flag-{region_data['country_code'].lower()}: {region_data['country']}"
                    # Anzeigen des spezifischen Skigebiets
                    with st.expander(f"{resort['Resort']}, {resort['Country_DE']}"):
                        # Aufteilen des Layouts in drei Spalten für eine übersichtliche Darstellung
                        col_1, col_2 = st.columns((8, 2))
                        with col_1:
                            st.subheader(resort["Resort"])
                            if resort["API_Access"] != "":
                                st.link_button("🔴 Live", url=resort["API_Access"])
                        with col_2:
                            st.subheader(f"({resort['Highest point']}m)")
                        col1, col2, col3 = st.columns(3, gap="medium")
                        with col1:
                            # Anzeigen der Länderflagge, der Anzahl der blauen Pisten, und ob Schneekanonen verhanden sind
                            if (
                                region_data["country_code"] != ""
                                and region_data["country"] != ""
                            ):
                                st.write(region_string)
                            st.write(
                                f":large_blue_circle: {str(resort['Beginner slopes'])}km Blaue Pisten"
                            )
                            if resort["Snow cannons"] > 0:
                                st.write(":snowflake: Schneekanonen :heavy_check_mark:")
                            else:
                                st.write(":snowflake: Schneekanonen :x:")
                        with col2:
                            # Anzeigen des Preises, der Anzahl der roten Pisten, und ob Nightskiing möglich ist
                            st.write(f":euro: {str(resort['Price'])}€ pro Tag")
                            st.write(
                                f":red_circle: {str(resort['Intermediate slopes'])}km Rote Pisten"
                            )
                            if resort["Nightskiing"] == "Yes":
                                st.write(
                                    ":crescent_moon: Nachtskifahren :heavy_check_mark:"
                                )
                            else:
                                st.write(":crescent_moon: Nachtskifahren :x:")
                        with col3:
                            # Anzeigen der Anzahl der Lifte und der schwarzen Pisten
                            st.write(f"🚡 {str(resort['Total lifts'])} Lifte")
                            st.write(
                                f":black_circle: {str(resort['Difficult slopes'])}km Schwarze Pisten"
                            )
                            if resort["Snowparks"] == "Yes":
                                st.write(":snowboarder: Snowparks :heavy_check_mark:")
                            else:
                                st.write(":snowboarder: Snowparks :x:")
