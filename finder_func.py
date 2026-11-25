# Für Informationen der importierten Dateien bitte in den jeweiligen Dateien schauen!
import streamlit as st
import pandas as pd
import geopy.distance
from map import get_user_location 
from text_func import translate_countries_to_en, translate_country_to_de

class SearchRequest: # wir definieren eine Klasse für Such-Anfragen nach Skigebieten
    def __init__(self, location: str, distance: int, countries: list, cost: int, blue_slopes: int, red_slopes: int, 
                 black_slopes: int, slopes: int, snowparks: bool): # das ist der User Input mit den individuellen Präferenzen
        """Search request for the ski resorts"""

        if (isinstance(location, str) and isinstance(distance, int) and isinstance(countries, list) and 
            isinstance(cost, int) and isinstance(blue_slopes, int) and isinstance(red_slopes, int) and 
            isinstance(black_slopes, int) and isinstance(slopes, int) and isinstance(snowparks, bool)): # wir prüfen, ob die eingegebenen Parameter auch 
                                                                                                        # den erwarten Datenformaten entsprechen. Da wir Schieberegler usw. verwenden, sollte
                                                                                                        # das aber eigentlich kein Problem darstellen.
                coordinates = get_user_location(location) # wir nutzen die definierte Function für den Wandel der Adresse in Koordinaten
                if coordinates is not None:
                    self.__location = coordinates
                else:
                    raise ValueError("Ungültige Adresse") # falls keine Koordinaten ausgegeben werden (z.B. weil keine gültige Adresse eingegeben wurde), raisen wir einen ValueError
                self.__countries = translate_countries_to_en(countries) # wir nutzen unsere eigene Übersetzungsfunktion für den Wechsel zwischen deutschen und englischen Ländernamen
                self.distance = distance
                self.cost = cost
                self.blue_slopes = blue_slopes
                self.red_slopes = red_slopes
                self.black_slopes = black_slopes
                self.slopes = slopes # wir beschreiben alle Variablen
                self.__snowparks = ["Yes", "No"] if not snowparks else ["Yes"] # wenn Snowparks nicht ausdrücklich gewünscht sind, sind beide Möglichkeiten okay
                                                                               # wenn ausdrücklich Snowparks gewünscht sind, werden nur Skigebiete mit Snowparks angezeigt
        else:
            raise TypeError("Falscher Datentyp")

    @property
    def location(self) -> tuple[float]: # Wir formulieren getter und setter Methoden für die location
        return self.__location
        
    @location.setter
    def location(self, location: str):
        if isinstance(location, str):
            coordinates = get_user_location(location) # auch hier wandeln wir wieder die Adresse in ihre Koordinaten um
            if coordinates is not None:
                self.__location = coordinates # sofern alles funktioniert, beschreiben wir die Variable. Sonst gibt es einen ValueError
            else:
                raise ValueError("Ungültige Adresse")
        else:
            raise TypeError("Falscher Datentyp") # einen TypeError gibt es AUCH, wenn der Datentyp nicht stimmen sollte

    @property
    def countries(self) -> list: # genauso formulieren wir getter und setter für das Land
        return self.__countries
    
    @countries.setter
    def countries(self, countries: list):
        if isinstance(countries, list):
            self.__countries = translate_countries_to_en(countries) # hier nutzen wir unsere interne Übersetzungsfunktion für die Ländernamen
        else:
            raise TypeError("Falscher Datentyp") # auch hier gibt es für den Fall eines falschen Datentyps einen Typerror

    @property # wir formulieren wieder getter und setter, dieses Mal für die Snowpark-Variable
    def snowparks(self) -> tuple[str]:
        return self.__snowparks
    
    @snowparks.setter
    def snowparks(self, snowparks: bool):
        if isinstance(snowparks, bool):
            self.__snowparks = ("Yes", "No") if not snowparks else ("Yes") # diese Bedingung wurde bereits beschrieben. Standard ist Ja / Nein, nur wenn ausdrücklich Ja ausgewählt wurde,
                                                                           # werden auch nur Ski-Resorts mit Snowparks angezeigt
        else:
            raise TypeError("Falscher Datentyp")

    def __repr__(self): # wir erstellen einer __repr__ Methode für die Ausgabe des Objects
        """Representation of the search request"""

        return f"""Location: {self.location}, Distance: {self.distance}, Cost: {self.cost}, Blue slopes: {self.blue_slopes}, 
        Red slopes: {self.red_slopes}, Black slopes: {self.black_slopes}, Slopes: {self.slopes}, Snowparks: {self.snowparks}""" # die Ausgabe listet lediglich die Eingabe-Parameter auf

    def __hash__(self):
        """Hash function for the search request"""
        return hash(repr(self))

    def __eq__(self, other):
        """Equality function for the search request"""
        if isinstance(other, SearchRequest):
            return repr(self) == repr(other)
        else:
            return NotImplemented

@st.cache_data(hash_funcs={SearchRequest: (lambda x: x.__hash__())}, show_spinner='Abrufen der Daten')
def SearchResult(search: SearchRequest) -> pd.DataFrame:
        """Search result for the ski resorts"""

        pd.options.mode.copy_on_write = True

        df = pd.read_csv('data/resort_database_edited.csv', delimiter=',')
        df.index = df["ID"]

        resorts = df[(df["Country"].isin(search.countries)) & (df["Price"] <= search.cost) & (df["Beginner slopes"] >= search.blue_slopes) & (df["Intermediate slopes"] >= search.red_slopes) & (df["Difficult slopes"] >= search.black_slopes) & (df["Total slopes"] >= search.slopes) & (df["Snowparks"].isin(search.snowparks))]
        resorts["Resort"] = resorts["Resort"].str.replace('\?', '', regex=True)
        resorts["Distance"] = [round(geopy.distance.geodesic((df.loc[i]["Latitude"], df.loc[i]["Longitude"]), search.location).km, 1) for i in resorts.index]
        pd.to_numeric(resorts["Distance"], errors='coerce')
        resorts["Country_DE"] = [translate_country_to_de(df.loc[i]["Country"]) for i in resorts.index]

        resort_options = pd.read_csv('data/liftie_resorts_indexed.txt', delimiter=',')
        resorts["API_Access"] = [("/Live?slug=" + resort_options.loc[resort_options['ID'] == i, "Resort"].to_string(index=False)) if resort_options.loc[resort_options['ID'] == i, "Resort"].to_string(index=False) != "Series([], )" else "" for i in resorts.index]

        resorts = resorts[resorts["Distance"] <= search.distance]
        return resorts.sort_values(by=['Distance'])
        #return resorts[['Resort', 'Country_DE', 'Distance', 'API_Access']].sort_values(by=['Distance']).rename(columns={"Resort": "Skigebiet", "Country_DE": "Land", "Distance": "Entfernung [km]", "API_Access": "Live Daten"})
        #return resorts.sort_values(by=['Distance']).rename(columns={"Resort": "Skigebiet", "Country_DE": "Land", "Distance": "Entfernung [km]", "API_Access": "Live Daten"})
