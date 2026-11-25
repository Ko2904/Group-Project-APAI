# Libraries importieren
import streamlit as st
import requests
from urllib3.util.retry import Retry
import json

session = requests.Session() # mit requests Library eine Session aufbauen, um mehrere Anfragen zu poolen und nicht jedes mal
                             # eine völlig neue Verbindung aufzubauen (Wiederverwendung der unterliegenden TCP Verbindung)
retry = Retry(connect=0, backoff_factor=1) # Falls die Verbindung fehlschlägt, wird kein Reconnect versucht, damit die APIs nicht unnötig belastet werden
                                           # (mit urllib3)    
adapter = requests.adapters.HTTPAdapter(max_retries=retry) # Für unsere HTML-Requests definieren wird ein Adapter defeniert (d.h. Festlegung die Interaktionsmethode mit dem HTTP-Service fest)
session.mount('http://', adapter) #  Adapter sowohl mit http als auch mit https verknüpfen, um beide Protkolle abzudecken; eigenen Adapter inkludieren (inklusive der retry Einstellungen)
session.mount('https://', adapter)

@st.cache_data(show_spinner='Abrufen der Daten') # API-Anfrage cachen mit Streamlit
                                                 # Reduktion der Anzahl an gestellten Anfragen an die APIs
def api_request(api: str, url: str, params: dict | bool={}) -> json: # Definieren der API Request Funktion, welche uns eine json Antwort liefert
    """Request to the API"""

    if api == "ski-resort-forecast": # definieren des Zugriffs auf die ski-resort-forecast API (u.a. für Live-Daten zu Schnee etc.)
        API_KEY = st.secrets['RAPID-API-KEY'] # der API-Key ist in Streamlit integriert (und nicht in GitHub sichtbar)

        headers = {
            'X-RapidAPI-Key': API_KEY,
            'X-RapidAPI-Host': "ski-resort-forecast.p.rapidapi.com" # senden des HTML Header inklusive dem API-Key
        }
    elif api == "x-windy-api":  # definieren des Zugriffs auf die windy-API, welche uns Zugang zu Live-Cams verschafft
        API_KEY = st.secrets['X-WINDY-API-KEY'] # auch hier wird ein API-Key benötigt

        headers = {
            'X-WINDY-API-KEY': API_KEY,
        }
    elif api == "liftie": # diese API benötigt keinen API-Key (d.h. keinen Header)
        headers = {}
    else:
        headers = {} # definieren etwaiger weiterer API-Anfragen (sofern es welche gibt), dass standardmässig KEIN API-Key gesendet wird

    response = session.get(url, headers=headers, params=params) # das ist die eigentliche HTML Abfrage (inklusive der definierten Header + Parameter)
    return response.json() # als Antwort kommt ein String im JSON-Format

@st.cache_data(ttl=600, show_spinner='Abrufen der Daten') # Nutzung des eingebauten Streamlit cachings
                                                          # definieren eines ttl (time to live) von 600s (=10min) -> das hat mit den konkreten Eigenschaften der APIs zu tun
                                                          # dies wird vor allem für die Windy-API genutzt

def api_request_10min(api: str, url: str, params: dict | bool={}) -> str: # erneutes definieren der API Request Funktion
    """Request to the API that is cached for 10 minutes"""

    if api == "ski-resort-forecast": # auch hier wieder der Zugriff auf die ski-resort-forecast API inklusive dem API-Key
        API_KEY = st.secrets['RAPID-API-KEY']

        headers = {
            'X-RapidAPI-Key': API_KEY, # analog zu oben senden wird der Key per Header gesendet
            'X-RapidAPI-Host': "ski-resort-forecast.p.rapidapi.com"
        }
    elif api == "x-windy-api": # auch hier wieder der Zugriff auf die windy API inklusive dem API-Key
        API_KEY = st.secrets['X-WINDY-API-KEY']

        headers = {
            'X-WINDY-API-KEY': API_KEY,
        }
    elif api == "liftie": # auch hier braucht die liftie API keinen API-Key
        headers = {}
    else:
        headers = {}

    response = session.get(url, headers=headers, params=params) # analog zu oben senden wird der eigentliche GET-Request getätigt
    return response.json()

@st.cache_data
def get_resort_options(): # laden einer Liste von Skigebieten mit Live-Daten aus einer Text-Datei
    with open('data/liftie_resorts.txt', 'r') as f: # entsprechend dem Text-Dateien Inhalt werden die Daten importiert und gesplittet
            return f.read().split('\n')
    
@st.cache_data # cachen und laden der Informationen aus der global.css Datei, welche lediglich des Applikationsdesigns dient 
def load_css():
    with open('global.css', 'r') as f:
            return f.read()
    
@st.cache_data # cachen und laden der Informationen aus der liftie_example.json. Dies ist v.a. für den Fall, dass unsere Verbindung zu den APIs mal fehlschlagen sollte. Die Hard-Copy bietet also eine Notlösung.
def get_example_resort():
    return json.load(open('data/liftie_example.json'))

@st.cache_data # auch das weather_example.json ist eine Hard-Copy Notlösung für den Fall eines Fehlers
def get_example_weather():
    return json.load(open('data/weather_example.json'))
