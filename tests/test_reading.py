import pytest
import requests

from modules.air_quality import (
    AirQualityClient,
    AirQualityError,
    AirReading,
    NetworkError,
    Place,
)

PLACE = Place("Abuja, Nigeria", 9.06, 7.49)


def make_data(ozone=40.0):
    return {
        "current": {
            "time": "2026-11-03T14:00", "us_aqi": 120, "pm2_5": 45.0, "pm10": 80.0,
            "ozone": ozone, "nitrogen_dioxide": 20.0, "sulphur_dioxide": None,
            "carbon_monoxide": 300.0,
        },
        "hourly": {
            "time": ["2026-11-03T14:00", "2026-11-03T15:00"],
            "us_aqi": [120, 110], "pm2_5": [45.0, 40.0], "pm10": [80.0, 70.0],
            "ozone": [ozone, None], "nitrogen_dioxide": [20.0, 18.0],
            "sulphur_dioxide": [None, None], "carbon_monoxide": [300.0, 290.0],
        },
    }


class FakeResponse:
    def __init__(self, data=None, status=200, not_json=False):
        self.data, self.status_code, self.not_json = data, status, not_json

    def json(self):
        if self.not_json:
            raise ValueError("not json")
        return self.data


def fake_get(monkeypatch, response):
    monkeypatch.setattr(requests, "get", lambda *a, **k: response)


def fake_data(monkeypatch, data):
    monkeypatch.setattr(AirQualityClient, "_get", lambda self, url, params: data)


# ---- AirReading ----
def test_to_dict_and_back():
    reading = AirReading("Abuja", 9.06, 7.49, "2026-11-03T14:00", aqi=120, pm2_5=45.0)
    assert AirReading.from_dict(reading.to_dict()) == reading


# ---- fetch ----
def test_missing_ozone(monkeypatch):
    fake_data(monkeypatch, make_data(ozone=None))
    current, _ = AirQualityClient().fetch(PLACE)
    assert current.ozone is None
    assert "ozone" in current.missing and "so2" in current.missing
    assert current.aqi == 120


def test_hourly_forecast(monkeypatch):
    fake_data(monkeypatch, make_data())
    current, hourly = AirQualityClient().fetch(PLACE)
    assert current.no2 == 20.0
    assert len(hourly) == 2 and hourly[1].ozone is None


@pytest.mark.parametrize("data", [{}, {"hourly": {}}])
def test_no_current_block(monkeypatch, data):
    fake_data(monkeypatch, data)
    with pytest.raises(AirQualityError):
        AirQualityClient().fetch(PLACE)


# ---- _get ----
def test_network_down_retries_once(monkeypatch):
    calls = []

    def fail(*a, **k):
        calls.append(1)
        raise requests.ConnectionError()

    monkeypatch.setattr(requests, "get", fail)
    with pytest.raises(NetworkError):
        AirQualityClient()._get("http://x", {})
    assert len(calls) == 2


def test_server_error(monkeypatch):
    fake_get(monkeypatch, FakeResponse(status=503))
    with pytest.raises(AirQualityError):
        AirQualityClient()._get("http://x", {})


def test_not_json(monkeypatch):
    fake_get(monkeypatch, FakeResponse(not_json=True))
    with pytest.raises(AirQualityError):
        AirQualityClient()._get("http://x", {})


def test_api_error_message(monkeypatch):
    fake_get(monkeypatch, FakeResponse({"error": True, "reason": "Bad latitude"}))
    with pytest.raises(AirQualityError, match="Bad latitude"):
        AirQualityClient()._get("http://x", {})


def test_good_response(monkeypatch):
    fake_get(monkeypatch, FakeResponse({"current": {}}))
    assert AirQualityClient()._get("http://x", {}) == {"current": {}}