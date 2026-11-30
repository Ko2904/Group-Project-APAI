from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

geolocator = Nominatim(
    user_agent=(
        "SlopeSeeker/1.0 "
        "(+https://github.com/Ko2904/Group-Project-APAI; "
        "contact: https://github.com/Ko2904/Group-Project-APAI/issues)"
    )
)
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)
reverse = RateLimiter(geolocator.reverse, min_delay_seconds=1)

def get_user_location(location_input: str) -> tuple:
    """Get the user's location based on the input string"""

    location_user = geocode(location_input)

    if location_user is not None:
        return (location_user.latitude, location_user.longitude)
    else:
        return None
 

def get_resort_region(coordinates: tuple) -> dict:
    """Get the resort's region and country based on the coordinates"""

    location = reverse(coordinates, language='en', exactly_one=True)
    address = location.raw['address']
    result = {}
    result['region'] = address.get('state', '')
    result['country'] = address.get('country', '')
    result['country_code'] = address.get('country_code', '')
    return result
