def compute_comparison_sentence(name1,aqi1, name2, aqi2):
    if aqi1 is None and aqi2 is None:      # both missing
        return f"No winner: AQI is unavailable for {name1} and {name2}."
    if aqi1 is None:      # only name1 missing
        return f"No winner: AQI is unavailable for {name1}."
    if aqi2 is None:      # only  name2 missing
        return f"No winner: AQI is unavailable for {name2}."
    if aqi1 == aqi2:      # same AQI
        return f"No winner: {name1} and {name2} have the same AQI ({aqi1})."
    cleaner, dirtier = (name1,name2) if aqi1 < aqi2 else (name2, name1)
    diff = abs(aqi1 - aqi2)  
    return f"{cleaner} is cleaner than {dirtier} by {diff} AQI points."
def hourly_series(hourly):
    """Return (labels, values) for the AQI line. Skip entries with no AQI."""
    labels = []
    values = []
    for item in hourly or []:
        if item.aqi is not None:
            labels.append(item.timestamp[11:16])   # "HH:MM" from an ISO timestamp
            values.append(float(item.aqi))
    return labels, values