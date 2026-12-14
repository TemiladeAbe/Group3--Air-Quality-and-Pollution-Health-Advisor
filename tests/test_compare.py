from types import SimpleNamespace 
from modules.compare import compute_comparison_sentence, hourly_series

def test_both_missing():
        assert "No winner" in compute_comparison_sentence("A", None, "B", None)

def test_one_missing():
        result = compute_comparison_sentence("A", None, "B", 50)
        assert "No winner" in result
        assert "A" in result

def test_same_aqi():
        assert "No winner" in compute_comparison_sentence("A", 80, "B", 80)

def test_normal():
        assert compute_comparison_sentence("Lagos", 80, "Abuja", 120) == \
            "Lagos is cleaner than Abuja by 40 AQI points."      
                          
def test_hourly_series_normal():
    hourly = [SimpleNamespace(timestamp="2026-11-03T14:00", aqi=50),
              SimpleNamespace(timestamp="2026-11-03T15:00", aqi=70)]
    assert hourly_series(hourly) == (["14:00", "15:00"], [50.0, 70.0])


def test_hourly_series_skips_missing():
    hourly = [SimpleNamespace(timestamp="2026-11-03T14:00", aqi=50),
              SimpleNamespace(timestamp="2026-11-03T15:00", aqi=None)]
    assert hourly_series(hourly) == (["14:00"], [50.0])
    assert hourly_series(None) == ([], [])