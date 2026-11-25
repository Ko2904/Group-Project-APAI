import streamlit as st
import pandas as pd
import geopy.distance
from map import get_user_location 
from api_connection import LIFTRADAR_COUNTRIES

class SearchRequest:
    def __init__(self, location: str, distance: int, countries: list, cost: int, blue_slopes: int, red_slopes: int, 
                 black_slopes: int, slopes: int, snowparks: bool):
        """Search request for the ski resorts"""

        if (isinstance(location, str) and isinstance(distance, int) and isinstance(countries, list) and 
            isinstance(cost, int) and isinstance(blue_slopes, int) and isinstance(red_slopes, int) and 
            isinstance(black_slopes, int) and isinstance(slopes, int) and isinstance(snowparks, bool)):
                coordinates = get_user_location(location)
                if coordinates is not None:
                    self.__location = coordinates
                else:
                    raise ValueError("Invalid address")
                self.__countries = list(countries)
                self.distance = distance
                self.cost = cost
                self.blue_slopes = blue_slopes
                self.red_slopes = red_slopes
                self.black_slopes = black_slopes
                self.slopes = slopes
                self.__snowparks = ["Yes", "No"] if not snowparks else ["Yes"]
        else:
            raise TypeError("Invalid input type")

    @property
    def location(self) -> tuple[float]:
        return self.__location
        
    @location.setter
    def location(self, location: str):
        if isinstance(location, str):
            coordinates = get_user_location(location)
            if coordinates is not None:
                self.__location = coordinates
            else:
                raise ValueError("Invalid address")
        else:
            raise TypeError("Invalid input type")

    @property
    def countries(self) -> list:
        return self.__countries
    
    @countries.setter
    def countries(self, countries: list):
        if isinstance(countries, list):
            self.__countries = list(countries)
        else:
            raise TypeError("Invalid input type")

    @property
    def snowparks(self) -> tuple[str]:
        return self.__snowparks
    
    @snowparks.setter
    def snowparks(self, snowparks: bool):
        if isinstance(snowparks, bool):
            self.__snowparks = ("Yes", "No") if not snowparks else ("Yes")
        else:
            raise TypeError("Invalid input type")

    def __repr__(self):
        """Representation of the search request"""

        return f"""Location: {self.location}, Distance: {self.distance}, Cost: {self.cost}, Blue slopes: {self.blue_slopes}, 
        Red slopes: {self.red_slopes}, Black slopes: {self.black_slopes}, Slopes: {self.slopes}, Snowparks: {self.snowparks}"""

    def __hash__(self):
        """Hash function for the search request"""
        return hash(repr(self))

    def __eq__(self, other):
        """Equality function for the search request"""
        if isinstance(other, SearchRequest):
            return repr(self) == repr(other)
        else:
            return NotImplemented

@st.cache_data(hash_funcs={SearchRequest: (lambda x: x.__hash__())}, show_spinner='Loading data...')
def SearchResult(search: SearchRequest) -> pd.DataFrame:
        """Search result for the ski resorts"""

        pd.options.mode.copy_on_write = True

        df = pd.read_csv('data/resort_database_edited.csv', delimiter=',')
        df.index = df["ID"]

        supported_countries = set(LIFTRADAR_COUNTRIES.values())
        resorts = df[
            (df["Country"].isin(search.countries) & df["Country"].isin(supported_countries))
            & (df["Price"] <= search.cost)
            & (df["Beginner slopes"] >= search.blue_slopes)
            & (df["Intermediate slopes"] >= search.red_slopes)
            & (df["Difficult slopes"] >= search.black_slopes)
            & (df["Total slopes"] >= search.slopes)
            & (df["Snowparks"].isin(search.snowparks))
        ]
        resorts["Resort"] = resorts["Resort"].str.replace('\?', '', regex=True)
        resorts["Distance"] = [round(geopy.distance.geodesic((df.loc[i]["Latitude"], df.loc[i]["Longitude"]), search.location).km, 1) for i in resorts.index]
        pd.to_numeric(resorts["Distance"], errors='coerce')

        resorts = resorts[resorts["Distance"] <= search.distance]
        return resorts.sort_values(by=['Distance'])
