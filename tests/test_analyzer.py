from modules.analyzer import HealthRiskAnalyzer, cleanest_windows, format_window, fallback_summary
from types import SimpleNamespace

def test_aqi_80():
    v = HealthRiskAnalyzer().all_verdicts(80)
    assert v["General public"].level == "Safe"
    assert v["Children"].level == "Caution"

def test_aqi_160_asthma():
    assert HealthRiskAnalyzer().outdoor_verdict(160, "Asthma / respiratory").level== "Avoid"

def test_none_aqi():
    assert HealthRiskAnalyzer().outdoor_verdict(None, "Children").level == "Unknown"

def test_dominant_pollutant(): 
    r = SimpleNamespace(pm2_5=45.0, pm10=80.0, ozone=60.0, no2=20.0)
    assert HealthRiskAnalyzer().dominant_pollutant(r) =="pm2_5"      

def test_n95_advice():
    r = SimpleNamespace(aqi=180, pm2_5=90.0, pm10=100.0, ozone=40.0, no2=20.0)
    advice = HealthRiskAnalyzer().protective_advice(r, "General public")
    assert "N95" in advice["Mask"]
    assert set(advice) == {"Mask", "Windows", "Indoor air", "Activity"} 

def make_hourly():
    data = [(14, 120), (15, 110), (16, 95), (17, 80), (18, 70), (19, 85)]
    return [SimpleNamespace(timestamp=f"2026-11-03T{h:02d}:00", aqi=a) for h, a in data]

def test_cleanest_windows():
    best, worst, window = cleanest_windows(make_hourly(), "2026-11-03T14:00")
    assert best[1].aqi == 70
    assert worst[1].aqi == 120
    assert window[0].hour == 17
    assert window[2] == 75

def test_format_window_none():
    assert format_window(None) == "No clean window found"

def test_fallback_no_aqi():
    r = SimpleNamespace(aqi=None, pm2_5=None, pm10=None, no2=None)
    assert "No air quality data" in fallback_summary(r, "Children", (None, None, None))

def test_fallback_mentions_n95():
    r = SimpleNamespace(aqi=180, pm2_5=90.0, pm10=100.0, ozone=40.0, no2=20.0)
    text = fallback_summary(r, "General public", (None, None, None))
    assert "N95" in text
def test_fallback_pollutant():
    r = SimpleNamespace(aqi=90, pm2_5=5.0, pm10=10.0, ozone=20.0, no2=60.0)
    text = fallback_summary(r, "General public", (None, None, None))
    assert "nitrogen dioxide" in text

def test_activity_is_text():
    r = SimpleNamespace(aqi=30, pm2_5=5.0, pm10=10.0, ozone=40.0, no2=10.0)
    advice = HealthRiskAnalyzer().protective_advice(r, "General public")
    assert isinstance(advice["Activity"], str)
