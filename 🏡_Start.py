# streamlit run 🏡_Start.py 

# Libraries importieren
import streamlit as st
from PIL import Image # für den Import des Logos (Bildverarbeitung)
from api_connection import load_css # für den Import der .css-Design-Datei

st.session_state.update(st.session_state) # Workaround to keep session state between pages
                                          # Damit die Sessionstate-Variablen (z.B. Adresse) gleich bleiben, auch wenn man zwischen den 
                                          # Tabs (d.h. Finder und Live) wechselt -> ansonsten müsste man immer neu die Variablen eingeben
st.set_page_config(page_title="SlopeSeeker · Startseite", page_icon="logo.png") # Seitenkonfiguration inkl. Titel und Logo

st.sidebar.html(f'<style>{load_css()}</style>') # Definition der linken Navigationsseite
st.sidebar.markdown("""
<div class="footer">
<a style='color: gray;' href='https://github.com/Jul79/SlopeSeeker/issues'>🪲 Bug melden</a>
</div>
""", unsafe_allow_html=True) # Weiterleitung zu GitHub um potenzielle Bugs zu melden

st.title("SlopeSeeker", anchor="SlopeSeeker") # Titeleingabe
st.header("🏡 Start", anchor="Start", divider="blue") # Design des Titels; Divider erstellt eine Trennlinie unter dem Titel

col1, col2 = st.columns([2, 4]) # Verlinkung zu den Seiten inkl. kurzer Beschreibung der verfügbaren Funktionen
col1.page_link("pages/1_🔴_Live.py", label="Live Daten", icon="🔴") 
col1.page_link("pages/2_⚙️_Finder.py", label="Skigebiet Finder", icon="⚙️")
col2.write("Live Daten und Wetterinformationen zu Skigebieten abrufen")
col2.write("Das passende Skigebiet für Dich finden")

headerIMG = Image.open("header.png") # Import des Image-Fotos
st.image(headerIMG)