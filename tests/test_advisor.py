import types
import pytest
import requests

from modules.advisor import GeminiAdvisor, AdvisorError

class FakeResponse:
    def __init__(self, status_code, data):
        self.status_code = status_code
        self._data = data

    def json(self):
        return self._data

READING = types.SimpleNamespace(
    location="Abuja", timestamp="2026-11-03T14:00", aqi=120, pm2_5=45.0,pm10=80.0, ozone=None,no2=20.0,
)

def test_no_key_raises(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    advisor = GeminiAdvisor(api_key="")
    with pytest.raises(AdvisorError):
        advisor.explain(READING, "Children", "Caution", "18:00")

def test_rate_limit_429(monkeypatch):
    monkeypatch.setattr("modules.advisor.requests.post", lambda *a, **k: FakeResponse(429, {}))
    advisor = GeminiAdvisor(api_key="fake")
    with pytest.raises(AdvisorError):
        advisor.explain(READING, "Children", "Caution", "18:00")

def test_network_error(monkeypatch):
    def fake_post(*a, **k):
        raise requests.ConnectionError()     
    monkeypatch.setattr("modules.advisor.requests.post", fake_post)
    advisor = GeminiAdvisor(api_key="fake")
    with pytest.raises(AdvisorError):
        advisor.explain(READING, "Children", "Caution", "18:00")    

def test_no_candidates(monkeypatch):
    monkeypatch.setattr("modules.advisor.requests.post", lambda *a, **k: FakeResponse(200, {}))
    advisor = GeminiAdvisor(api_key="fake")
    with pytest.raises(AdvisorError):
        advisor.explain(READING, "Children", "Caution", "18:00")

def test_success_return_text(monkeypatch):
    good = {"candidates": [{"content": {"parts": [{"text": "  Hello  "}]}}]}        
    monkeypatch.setattr("modules.advisor.requests.post", lambda *a, **k: FakeResponse(200, good))
    advisor = GeminiAdvisor(api_key="fake")
    assert advisor.explain(READING, "Children", "Caution", "18:00") == "Hello"
    
