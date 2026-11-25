# die folgende Datei bietet uns eine interne Konversion der Ländernamen / Skigebietsnamen in das jeweilig benötigte Format (d.h. zum Beispiel kurzer Country Code,
# deutscher / englischer Ländername etc.)

from country_list import countries_for_language # wir nutzen die Python country_list Library (interne Python Library)

countries_de = dict(countries_for_language('de')) # wir importieren die englischen und duetschen Ländernamen
countries_en = dict(countries_for_language('en'))

def to_slug(name: str) -> str: # von Namen zum Smiley-Symbol der Flagge
    """Convert a human-readable name to a resort slug"""
    return name.replace(' ', '-').lower()

def to_name(slug: str) -> str: # vom Smiley-Symbol zu einem Namen
    """Convert a resort slug to a human-readable name"""
    return slug.replace('-', ' ').title()

def translate_countries_to_en(input: list) -> list: # Übersetzung der deutschen Länder in englische Begriffe
    result = []

    for code, name in countries_de.items():
            if name in input:
                result.append(countries_en[code]) # wir nutzen den Country Code
    
    return result

def translate_country_to_de(input: str) -> str: # Übersetzung der englischen Länder in deutsche Begriffe
    result = ""
         
    for code, name in countries_en.items():
            if name == input:
                result = countries_de[code]
    
    return result

# Übersetzung der Monate von Englisch zu Deutsch
# Locale funktioniert nur eingeschränkt, wenn es in der Streamlit-Cloud läuft
def translate_month(input: str) -> str:
    """Translate first three letters of month from English to German"""
    
    months = {'Jan': 'Jan', 'Feb': 'Feb', 'Mar': 'Mär', 'Apr': 'Apr', 'May': 'Mai', 'Jun': 'Jun', 'Jul': 'Jul', 'Aug': 'Aug', 'Sep': 'Sep', 'Oct': 'Okt', 'Nov': 'Nov', 'Dec': 'Dez'}
    return months[input]
