# Libraries importieren
import streamlit as st
import folium
from streamlit_folium import folium_static
import geopy.distance
import requests.exceptions
from PIL import UnidentifiedImageError
import locale
from datetime import datetime
import os
import json

# Eigene Funktionen importieren
from streamlit_grid import Grid
from map import get_user_location, get_resort_region
from api_connection import api_request, api_request_10min, get_resort_options, get_example_resort, get_example_weather, load_css
from text_func import to_slug, to_name, translate_month

st.session_state.update(st.session_state) # Workaround um session_state zwischen den Seiten zu behalten

# Locale für Regionesspezifischen Output setzten
locale.setlocale(locale.LC_ALL, '')
st.set_page_config(page_title="SlopeSeeker · Live", page_icon="logo.png")

# Änderung des Standard Streamlit CSS um Hyperlinks zu verändern und den Header zu verstecken
st.sidebar.html(f'<style>{load_css()}</style>')

# Bug-Report Link im Sidebar-Footer
st.sidebar.markdown("""
<div class="footer">
<a style='color: gray;' href='https://github.com/Jul79/SlopeSeeker/issues'>🪲 Bug melden</a>
</div>
""", unsafe_allow_html=True)

# Initialisierung der session_state Variablen
if "address" not in st.session_state or st.session_state['address'] == "":
    st.session_state["address"] = "Dufourstrasse 50, 9000 St. Gallen, Schweiz"

# Liste an verfügbaren Skigebierten importieren
resort_options = get_resort_options()

# query_params überprüfen
if "slug" in st.query_params:
    try:
        default_index = resort_options.index(st.query_params["slug"])
    except:
        st.error("Fehler: Ungültiges Skigebiet")
else:
    default_index = resort_options.index('soelden')

# Benutzer Input
location_input = st.text_input(':house_with_garden: Wohnort', autocomplete="street-address", key='address')
resort_name = st.selectbox(':skier: Name des Skigebiets', options=[to_name(resort) for resort in resort_options], index=default_index)
resort_slug = to_slug(resort_name)

# Slot für Fehlermeldungen
info = st.empty()
resort = {}

# Abrufen der Skigebietsdaten
with st.spinner('Abrufen der Daten'):
    try:
        # Nutzung der Liftie API
        resort = api_request("liftie.info", "https://liftie.info/api/resort/" + resort_slug, False)
    except (requests.exceptions.ConnectionError, requests.exceptions.JSONDecodeError) as e:
        # Fehler Handling
        os.write(1, bytes(str(e), 'utf-8'))
        st.error(f"Fehler: Zulässige Anzahl an Anfragen überschritten", icon='⚠️')
        # Beispieldaten importieren
        resort = json.load(open('data/liftie_example.json'))
    except Exception as e:
        os.write(1, bytes(str(e), 'utf-8'))
        st.error(f"Fehler ({e})", icon='⚠️')
        # Beispieldaten importieren
        resort = json.load(open('data/liftie_example.json'))

# Skigebietsdaten überprüfen
if 'name' not in resort:
    resort = get_example_resort()

# Abrufen der Schneedaten
try:
    # Nutzung der Ski Resort Forecast API (von RapidAPI)
    current_snow_conditions = api_request("ski-resort-forecast", "https://ski-resort-forecast.p.rapidapi.com/" + resort_name + "/snowConditions", params={'units': 'm'})
except requests.exceptions.ConnectionError as e:
    # Fehler Handling (Verbindung)
    os.write(1, bytes(str(e), 'utf-8'))
    # Fehlermeldung anzeigen
    info.error(f"Fehler: Zulässige Anzahl an Anfragen überschritten", icon='⚠️')
    # Beispieldaten importieren
    current_snow_conditions = get_example_weather()
except json.JSONDecodeError as e:
    # Fehler Handling (JSON)
    os.write(1, bytes(str(e), 'utf-8'))
    # Fehlermeldung anzeigen
    info.warning("Warnung: Inaktuelle Schneedaten")
    # Beispieldaten importieren
    current_snow_conditions = get_example_weather()
except Exception as e:
    os.write(1, bytes(str(e), 'utf-8'))
    # Fehlermeldung anzeigen
    info.error(f"Fehler ({e})", icon='⚠️')
    # Beispieldaten importieren
    current_snow_conditions = get_example_weather()

location_resort = (resort['ll'][1], resort['ll'][0])
try:
    # Koordinaten zum Standort des Benutzers abrufen
    location_user = get_user_location(location_input)
    # Region und Land/Ländercode des Skigebiets abrufen
    region_data = get_resort_region(location_resort)
except (geopy.exc.GeocoderUnavailable, AttributeError) as e:
    # Fehler mit Standardposition
    location_user = (47.4300025, 9.372218409002015)
    # Definition der Variablen
    region_data = {'region': 'N/A', 'country': 'N/A', 'country_code': 'UN'}
    default_address = "Dufourstrasse 50, 9000 St. Gallen, Schweiz"
    # Fehlermeldung
    info.error(f"Fehler: Geocoder nicht verfügbar ({e})", icon='⚠️')

st.header(f""":snow_capped_mountain: {resort['name']}""", anchor="Skigebiet", divider="blue")
st.sidebar.header(":red_circle: Live")
# Anchor Link für die Sidebar
st.sidebar.write(f"<a style='color: gray;' href='#Skigebiet'>:snow_capped_mountain: {resort['name']}</a>", unsafe_allow_html = True) # Workaround for anchor links

with st.container():
    col1, col2 = st.columns((2, 3))
    # Region sowie Länderdaten und -flagge
    if region_data['region'] != '':
        col1.markdown(f"""{region_data['region']},  
                      **{region_data['country']} :flag-{region_data['country_code'].lower()}:**""")
    else :
        col1.markdown(f"""**{region_data['country']} :flag-{region_data['country_code'].lower()}:**""")

    if location_user is not None:
        # Anzeigen der Karte mit Skigebiet und Standort
        distance = round(geopy.distance.geodesic(location_resort, location_user).km, 1)
        col1.metric(label="Distanz", value=f"{str(distance).replace('.',',')}km")

        m = folium.Map(location=location_resort, zoom_start=6, zoom_control=False, scrollWheelZoom=False, dragging=False)    	
        folium.TileLayer('cartodbpositron').add_to(m)
        # Hinzufügen der Marker
        folium.Marker(location_user, tooltip='Wohnort', icon=folium.Icon(color='gray', icon_color='#3c9df3')).add_to(m)
        folium.Marker(location_resort, tooltip=resort['name'], icon=folium.Icon(color='gray', icon_color='#3c9df3')).add_to(m)
        # Verbindungslinie zwischen Standort und Skigebiet
        folium.PolyLine(locations=(location_user, location_resort), weight=5, color='gray').add_to(m)

        with col2:
            folium_static(m, height=250, width=400)
    else:
        info.error('Fehler: Wohnort konnte nicht gefunden werden', icon='⚠️')

st.header(":ski: Lifte", anchor="Lifte", divider="blue")
# Anchor Link für die Sidebar
st.sidebar.write("<a style='color: gray;' href='#Lifte'>:ski: Lifte</a>", unsafe_allow_html = True)

lift_stats = resort['lifts']['stats']
# Anzahl der Lifte insgesamt
number_of_lifts = lift_stats['open'] + lift_stats['hold'] + lift_stats['scheduled'] + lift_stats['closed']
st.markdown(f"""{lift_stats['open']} :white_check_mark: | {lift_stats['hold']} :warning: | 
                            {lift_stats['scheduled']} :hourglass_flowing_sand: | {lift_stats['closed']} :x:""")

if number_of_lifts != 0:
    lifts_container = st.container(height=250, border=True)
    with lifts_container:
        # Container über die Öffnung von Skiliften
        lc1, lc2 = st.columns(2)
        lifts = dict(resort['lifts']['status'])
        for lift, status in lifts.items():
            # Aufteilung in zwei Spalten
            # Erste Spalte
            if list(lifts.keys()).index(lift) <= len(lifts) / 2:
                if status == 'open':
                    lc1.markdown(f""":white_check_mark: {lift}""")
                elif status == 'hold':
                    lc1.markdown(f""":warning: {lift}""")
                elif status == 'scheduled':
                    lc1.markdown(f""":hourglass_flowing_sand: {lift}""")
                elif status == 'closed':
                    lc1.markdown(f""":x: {lift}""")
            # Zweite Spalte
            else:
                if status == 'open':
                    lc2.markdown(f""":white_check_mark: {lift}""")
                elif status == 'hold':
                    lc2.markdown(f""":warning: {lift}""")
                elif status == 'scheduled':
                    lc2.markdown(f""":hourglass_flowing_sand: {lift}""")
                elif status == 'closed':
                    lc2.markdown(f""":x: {lift}""")

elif number_of_lifts == 0:
    st.info('Anzahl (offener) Lifte unbekannt')

st.header(":snowflake: Schnee", anchor="Schnee", divider="blue")
# Anchor Link für die Sidebar
st.sidebar.write("<a style='color: gray;' href='#Schnee'>:snowflake: Schnee</a>", unsafe_allow_html = True)

with st.container():
    # Anzeigen der Schneedaten
    # Umformatierung des Datums des letzten Schneefalls auf Deutsch, %d. %B %Y
    lastSnowfallDate = datetime.strptime(current_snow_conditions['lastSnowfallDate'], '%d %b %Y').strftime('%d. %B %Y')
    lastSnowfallDate = f"{lastSnowfallDate.split(' ')[0]}  {translate_month(lastSnowfallDate.split(' ')[1])} {lastSnowfallDate.split(' ')[2]}"
    st.markdown(f"Letzter Neuschnee am **{lastSnowfallDate}**") 
    s1, s2 = st.columns(2)
    s1.metric(label=f"**Berg** ({current_snow_conditions['basicInfo']['topLiftElevation']})", value=str(current_snow_conditions['topSnowDepth']).replace('None','–'), delta=str(current_snow_conditions['freshSnowfall']).replace('None','–'))
    s2.metric(label=f"**Tal** ({current_snow_conditions['basicInfo']['botLiftElevation']})", value=str(current_snow_conditions['botSnowDepth']).replace('None','–'))

wp = st.empty()
if 'webcams' in resort:
    url = []
    title = []
    try:
        # Abrufen der Webcams (aufgrund von API nur für 10 min gecached)
        for i, webcam in enumerate(resort['webcams']):
            id = webcam['source'].split('/')[-1]
            params = {'include': 'images', 'lang': 'de'}
            # Nutzung der Windy-API
            data = api_request_10min("x-windy-api", "https://api.windy.com/webcams/api/v3/webcams/" + id, params=params)
            url += [data['images']['current']['preview']]
            title += [data['title']] 
    except UnidentifiedImageError as e:
        # Fehler Handling
        os.write(1, bytes(str(e), 'utf-8'))
        info.error(f"Fehler ({e})", icon='⚠️')
    except Exception as e:
        # Fehler Handlung
        os.write(1, bytes(str(e), 'utf-8'))
        info.error(f"Fehler ({e})", icon='⚠️')
    else:
        # Nutzung des eigenen streamlit_grid Moduls
        grid = Grid(2, 3)
        grid.fill(url, method=st.image, caption=title)
        wp.header(":camera_with_flash: Webcams", anchor="Webcams", divider="blue")
        # Anchor Link für die Sidebar
        st.sidebar.write("<a style='color: gray;' href='#Webcams'>:camera_with_flash: Webcams</a>", unsafe_allow_html = True)
