from dataclasses import asdict, dataclass, fields
from typing import Optional

import requests

from utils.validators import extract_number, validate_location_input

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

# the API's names -> our field names
API_FIELDS = {
    "us_aqi": "aqi",
    "pm2_5": "pm2_5",
    "pm10": "pm10",
    "ozone": "ozone",
    "nitrogen_dioxide": "no2",
    "sulphur_dioxide": "so2",
    "carbon_monoxide": "co",
}
VALUE_FIELDS = ("aqi", "pm2_5", "pm10", "ozone", "no2", "so2", "co")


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


@dataclass
class AirReading:
    location: str
    latitude: float
    longitude: float
    timestamp: str  # local time, YYYY-MM-DDTHH:MM
    aqi: Optional[float] = None
    pm2_5: Optional[float] = None
    pm10: Optional[float] = None
    ozone: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    co: Optional[float] = None

    @property
    def missing(self):
        """Names of the fields that have no value."""
        return [name for name in VALUE_FIELDS if getattr(self, name) is None]

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        known = {f.name for f in fields(cls)}
        return cls(**{key: value for key, value in data.items() if key in known})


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
            fields_to_check = ("admin1", "admin2", "country", "country_code")
            names = [result.get(f, "").lower() for f in fields_to_check]
            return sum(word in names for word in words)

        best = max(results, key=score)  # ties keep the API's first result
        parts = [best.get("name"), best.get("admin1"), best.get("country")]
        return Place(
            ", ".join(p for p in parts if p),
            best["latitude"],
            best["longitude"],
            best.get("country", ""),
        )

    def _get(self, url, params):
        """GET a JSON answer. Try twice, then turn every failure into our errors."""
        last_error = None
        for _attempt in range(2):
            try:
                response = requests.get(url, params=params, timeout=10)
            except (requests.Timeout, requests.ConnectionError):
                last_error = NetworkError(
                    "Could not connect. Check your internet connection."
                )
                continue  # retry once

            if response.status_code >= 500:
                raise AirQualityError(
                    "The air quality service is having problems. Try again later."
                )
            try:
                data = response.json()
            except ValueError:
                raise AirQualityError("The service sent an unreadable response.")
            if isinstance(data, dict) and data.get("error"):
                reason = data.get("reason", "unknown reason")
                raise AirQualityError(f"The service reported a problem: {reason}")
            return data
        raise last_error

    def _make_reading(self, place, timestamp, values):
        """Build one AirReading. extract_number turns missing data into None."""
        mapped = {
            ours: extract_number(values.get(api)) for api, ours in API_FIELDS.items()
        }
        return AirReading(
            place.name, place.latitude, place.longitude, timestamp or "", **mapped
        )

    def fetch(self, place):
        """Return (current reading, list of hourly readings for 3 days)."""
        names = ",".join(API_FIELDS)
        params = {
            "latitude": place.latitude,
            "longitude": place.longitude,
            "current": names,
            "hourly": names,
            "forecast_days": 3,
            "timezone": "auto",
        }
        data = self._get(AIR_QUALITY_URL, params)

        current_block = data.get("current")
        if not current_block:
            raise AirQualityError("No current air quality data for this location.")
        current = self._make_reading(place, current_block.get("time"), current_block)

        hourly_block = data.get("hourly") or {}
        times = hourly_block.get("time") or []

        def at(series, i):
            return series[i] if isinstance(series, list) and i < len(series) else None

        hourly = []
        for i, time_text in enumerate(times):
            values = {api: at(hourly_block.get(api), i) for api in API_FIELDS}
            hourly.append(self._make_reading(place, time_text, values))
        return current, hourly