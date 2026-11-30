import geopy.exc
import streamlit as st
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim, Photon

USER_AGENT = (
    "SkiSeeker/1.0 "
    "(+https://github.com/Ko2904/Group-Project-APAI; "
    "contact: https://github.com/Ko2904/Group-Project-APAI/issues)"
)
TIMEOUT_SECONDS = 10

# Nominatim is the primary geocoder. Photon (also OpenStreetMap-based, no key)
# is the fallback, because Nominatim often rate-limits shared cloud hosts.
# Exceptions are not swallowed so that a failing service can be told apart
# from an address that was not found.
_nominatim = Nominatim(user_agent=USER_AGENT, timeout=TIMEOUT_SECONDS)
_photon = Photon(user_agent=USER_AGENT, timeout=TIMEOUT_SECONDS)
_nominatim_geocode = RateLimiter(_nominatim.geocode, min_delay_seconds=1, max_retries=1, swallow_exceptions=False)
_nominatim_reverse = RateLimiter(_nominatim.reverse, min_delay_seconds=1, max_retries=1, swallow_exceptions=False)
_photon_geocode = RateLimiter(_photon.geocode, min_delay_seconds=1, max_retries=1, swallow_exceptions=False)
_photon_reverse = RateLimiter(_photon.reverse, min_delay_seconds=1, max_retries=1, swallow_exceptions=False)


def _with_fallback(primary, fallback, *args, **kwargs):
    """Call the primary geocoder and use the fallback if the primary fails."""

    try:
        return "nominatim", primary(*args, **kwargs)
    except geopy.exc.GeopyError as primary_error:
        try:
            return "photon", fallback(*args, **kwargs)
        except geopy.exc.GeopyError as fallback_error:
            raise geopy.exc.GeocoderUnavailable(
                f"Nominatim: {type(primary_error).__name__}; "
                f"Photon: {type(fallback_error).__name__}"
            ) from fallback_error


@st.cache_data(ttl=86400, show_spinner=False)
def get_user_location(location_input: str) -> tuple:
    """Get the user's location based on the input string.

    Returns None if the address was not found and raises
    geopy.exc.GeocoderUnavailable if no geocoding service is reachable.
    """

    _, location_user = _with_fallback(_nominatim_geocode, _photon_geocode, location_input)

    if location_user is not None:
        return (location_user.latitude, location_user.longitude)
    return None


@st.cache_data(ttl=86400, show_spinner=False)
def get_resort_region(coordinates: tuple) -> dict:
    """Get the resort's region and country based on the coordinates"""

    source, location = _with_fallback(
        _nominatim_reverse, _photon_reverse, coordinates, language="en", exactly_one=True
    )
    if location is None:
        return {"region": "", "country": "", "country_code": ""}

    if source == "nominatim":
        address = location.raw.get("address", {})
        country_code = address.get("country_code", "")
    else:
        address = location.raw.get("properties", {})
        country_code = address.get("countrycode", "")

    return {
        "region": address.get("state", ""),
        "country": address.get("country", ""),
        "country_code": country_code.lower(),
    }
