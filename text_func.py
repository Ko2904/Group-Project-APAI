def to_slug(name: str) -> str:
    """Convert a human-readable name to a resort slug"""
    return name.replace(' ', '-').lower()

def to_name(slug: str) -> str:
    """Convert a resort slug to a human-readable name"""
    return slug.replace('-', ' ').title()


def country_flag(country_code: str) -> str:
    code = country_code.upper()
    if len(code) != 2 or not code.isascii() or not code.isalpha() or code == "UN":
        return ""
    return "".join(chr(0x1F1E6 + ord(letter) - ord("A")) for letter in code)
