# Hier ist unsere interne Map Function gebaut
# Import der geopy Library
from geopy.geocoders import Nominatim # ermöglicht Wandel von Adressen in Koordinaten
from geopy.extra.rate_limiter import RateLimiter # Limit die Anfragen um die Richtlinien der API einzuhalten

geolocator = Nominatim(user_agent="SlopeSeeker")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1) # Einschränkung der Anfragen gemäss Richtlinien der API ein 
reverse = RateLimiter(geolocator.reverse, min_delay_seconds=1) # Dafür: Nutzung des Rate Limiters

def get_user_location(location_input: str) -> tuple: # User gibt seine Adresse als string
    """Get the user's location based on the input string"""

    location_user = geocode(location_input) # Umwandlung der string Adresse in Koordinaten (benötigt für die Map)

    if location_user is not None:
        return (location_user.latitude, location_user.longitude)
    else:
        return None # Falls die Adresse keinen Koordinaten zugewiesen werden kann, wird None zurückgegeben
 

def get_resort_region(coordinates: tuple) -> dict: # hier der umgekehrte Fall: Umwandlung der Koordinaten in Region und Land mit Ländercode
    """Get the resort's region and country based on the coordinates"""

    location = reverse(coordinates, language='de', exactly_one=True) # die reverse Function (oben definiert) erlaubt uns die umgekehrte Wandelung von Koordinaten in die Location
    address = location.raw['address']
    result = {}
    result['region'] = address.get('state', '') # die Adresse wird in eine Region, ein Land sowie einen Ländercode gesplittet
    result['country'] = address.get('country', '')
    result['country_code'] = address.get('country_code', '')
    return result
