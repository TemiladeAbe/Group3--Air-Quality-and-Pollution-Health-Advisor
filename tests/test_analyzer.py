from modules.analyzer import HealthRiskAnalyzer, cleanest_windows 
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
