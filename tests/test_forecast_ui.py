from components.forecast_ui import aqi_category, fmt


def test_aqi_categories():
    assert aqi_category(0)[0] == "Good"
    assert aqi_category(50)[0] == "Good"
    assert aqi_category(51)[0] == "Moderate"
    assert aqi_category(243)[0] == "Very Unhealthy"
    assert aqi_category(500)[0] == "Hazardous"


def test_missing_aqi():
    assert aqi_category(None)[0] == "No data"


def test_fmt():
    assert fmt(None) == "\u2014"
    assert fmt(45.04) == "45.0"
