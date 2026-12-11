from dataclasses import dataclass

import requests

from utils.validators import validate_location_input

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"


class AirQualityError(Exception):
    """Parent of all air quality errors."""


class NetworkError(AirQualityError):
    pass


class LocationUnavailableError(AirQualityError):
    pass


@dataclass
class Place:
    name: str
    latitude: float
    longitude: float
    country: str = ""


class AirQualityClient:
    def resolve(self, text):
        """Turn the user's text into a Place."""
        kind, value = validate_location_input(text)
        if kind == "coords":
            lat, lon = value
            return Place(f"{lat}, {lon}", lat, lon)

        city, _, hint = value.partition(",")
        params = {"name": city.strip(), "count": 10, "language": "en", "format": "json"}
        try:
            response = requests.get(GEOCODING_URL, params=params, timeout=10)
            response.raise_for_status()
            results = response.json().get("results")
        except (requests.Timeout, requests.ConnectionError):
            raise NetworkError("Could not connect. Check your internet connection.")
        except (requests.RequestException, ValueError):
            raise AirQualityError("The location service is not responding properly.")

        if not results:
            raise LocationUnavailableError(f"No place found for '{value}'.")

        words = [w.strip().lower() for w in hint.split(",") if w.strip()]

        def score(result):
            fields = ("admin1", "admin2", "country", "country_code")
            names = [result.get(f, "").lower() for f in fields]
            return sum(word in names for word in words)

        best = max(results, key=score)  # ties keep the API's first result
        parts = [best.get("name"), best.get("admin1"), best.get("country")]
        return Place(
            ", ".join(p for p in parts if p),
            best["latitude"],
            best["longitude"],
            best.get("country", ""),
        )