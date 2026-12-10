import re


class ValidationError(Exception):
    """Raised when the user's input is not acceptable."""


# two numbers separated by a comma, semicolon or space
COORD_RE = re.compile(
    r"^\s*([+-]?\d+(?:\.\d+)?)(?:\s*[,;]\s*|\s+)([+-]?\d+(?:\.\d+)?)\s*$"
)


def parse_coordinates(text):
    """Return (lat, lon), or None if the text is not coordinates."""
    match = COORD_RE.match(text)
    if match is None:
        return None

    lat, lon = float(match.group(1)), float(match.group(2))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValidationError("Latitude must be within ±90 and longitude within ±180.")
    return lat, lon


# starts with a letter, then letters, digits, spaces and , . ' - ( )
LOCATION_RE = re.compile(r"^[^\W\d_](?:[^\W_]|[ ,.'\-()])*$")


def validate_location_input(text):
    """Return ("coords", (lat, lon)) or ("name", cleaned_text)."""
    cleaned = " ".join(text.split())  # trim and collapse extra spaces
    if not cleaned:
        raise ValidationError("Please enter a city name or coordinates.")

    coords = parse_coordinates(cleaned)
    if coords is not None:
        return "coords", coords

    if not LOCATION_RE.match(cleaned):
        raise ValidationError("That doesn't look like a place name or coordinates.")
    return "name", cleaned