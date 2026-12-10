import pytest
import requests

from modules.air_quality import AirQualityClient, LocationUnavailableError, NetworkError


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def fake_get(monkeypatch, data):
    monkeypatch.setattr(requests, "get", lambda *a, **k: FakeResponse(data))


def test_hint_picks_best_match(monkeypatch):
    fake_get(monkeypatch, {"results": [
        {"name": "London", "country": "Canada", "latitude": 42.9, "longitude": -81.2},
        {"name": "London", "country": "United Kingdom", "latitude": 51.5, "longitude": -0.1},
    ]})
    assert AirQualityClient().resolve("London, United Kingdom").latitude == 51.5


def test_coordinates_need_no_search():
    assert AirQualityClient().resolve("9.07, 7.40").longitude == 7.40


def test_no_results(monkeypatch):
    fake_get(monkeypatch, {})
    with pytest.raises(LocationUnavailableError):
        AirQualityClient().resolve("Nowhere")


def test_network_down(monkeypatch):
    def fail(*a, **k):
        raise requests.ConnectionError()

    monkeypatch.setattr(requests, "get", fail)
    with pytest.raises(NetworkError):
        AirQualityClient().resolve("Abuja")