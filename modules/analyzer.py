from dataclasses import dataclass
from datetime import datetime, timedelta

@dataclass(frozen=True)
class Verdict:
    level: str  #"Safe", "Caution", "Avoid", "Unknown"
    icon: str
    message: str

class HealthRiskAnalyzer:
    BANDS = [ # (upper limit, label, clour)
        (50, "Good","#00e400"),
        (100, "Moderate", "#ffff00"),
        (150, "Unhealthy for Sensitive Groups", "#ff7e00"),
        (200, "Unhealthy", "#ff0000"),
        (300, "Very Unhealthy", "#8f3f97"),
    ]
    HAZARDOUS = ("Hazadous", "#7e0023")

    GROUP_LIMITS = { # (safe up to, caution up to )
        "General public": (100, 150),
        "Children": (50, 100),
        "Older adults": (50, 100),
        "Asthma / respiratory": (50, 100),
    }  
    WHO_GUIDELINES = {"pm2_5": 15, "pm10": 45, "ozone": 100, "no2": 25} 

    def band(self, aqi):
        if aqi is None:
            return ("Unknown", "#999999")
        for limit, label, colour in self.BANDS:
            if aqi <= limit:
                return (label, colour) 
            return self.HAZARDOUS 

    def outdoor_verdict(self, aqi, group):
        if  aqi is None:
            return Verdict("Unknown", "❓", "No air quality data, so no verdict ic possible.")
        safe, caution = self.GROUP_LIMITS[group]
        if aqi <= safe:
            return Verdict("Safe", "✅", f"Air is fine for {group.lower()} to be outside.")
        if aqi <= caution:
            return Verdict("Caution", "⚠️", f"Air is borderline. {group}: keep outdoor activity light and take breaks.")
        return Verdict("Avoid", "⛔", f"Air is unhealthy. {group}: avoid going outside if you can")

    def all_verdicts(self, aqi):
        return {group: self.outdoor_verdict(aqi, group) for group in self.GROUP_LIMITS}  


    def dominant_pollutant(self, reading):
        worst_name = None
        worst_ratio = 0
        for name, guideline in self.WHO_GUIDELINES.items():
            value = getattr(reading, name)
            if value is None:
               continue
            ratio = value / guideline
            if ratio > worst_ratio:
                worst_ratio = ratio
                worst_name = name
        return worst_name     

    def protective_advice(self, reading, group):
        aqi = reading.aqi
        level = self.outdoor_verdict(aqi, group).level
        pm = reading.pm2_5 or 0
        dominant = self.dominant_pollutant(reading)

        if aqi is not None and aqi > 100 and pm > 35:
            mask = "Wear an N95/FFP2 mask outdoors to filter fine particles"
        elif dominant == "ozone":
            mask = "Masks do not stop ozone, so limit time outside instead"
        else:
            mask = "No mask needed"

        poor = level in ("Caution", "Avoid")

        if aqi is None:
            windows = "No air quality data,so no window advice."
        elif poor:
            windows = "Keep windows closed to keep polluted air out."
        else:
            windows = "Fine to open windows for fresh air."

        if aqi is None:
            indoor = "No air quality data, so no indoor air advice."
        elif poor:
            indoor = ("Run a HEPA air purifier if you have one. " "Avoid frying food or burning candles indoors.")
        else:
            indoor = "No special action needed for indoor air."

        activity = {
            "Safe": "Normal outdoor activity is fine.",
            "Caution": "Keep outdoor activity light and take breaks.",
            "Avoid": "Stay indoors and skip outdoor exercise.",
            "Unknown": "No data, so check again later.",
        }    
                                

        return {"Mask": mask, "Windows": windows, "Indoor air": indoor, "Activity": activity}   
             
TS_FORMAT = "%Y-%m-%dT%H:%M"

def cleanest_windows(hourly, now_text):
    now = datetime.strptime(now_text, TS_FORMAT)
    end = now + timedelta(hours=24)

    usable = []
    for r in hourly:
        t = datetime.strptime(r.timestamp, TS_FORMAT)
        if now <= t <= end and 5 <= t.hour <= 22 and r.aqi is not None:
            usable.append((t, r))
            
    if not usable:
        return None, None, None

    best = min(usable, key=lambda p: p[1].aqi)
    worst = max(usable, key=lambda p: p[1].aqi)

       
    best_window = None
    best_avg = None
    for i in range(len(usable) - 1):
        t1, a = usable[i]
        t2, b = usable[i + 1]
        if t2 - t1 != timedelta(hours=1):
            continue
        avg = (a.aqi + b.aqi) / 2
        if best_avg is None or avg < best_avg:
            best_avg = avg
            best_window = (t1, t2, avg)

    return best, worst, best_window

def format_window(window):
    if window is None:
        return "No clean window found"
    t1, t2, avg = window
    # the window covers two hours, so it ends an hour after t2
    end = t2 + timedelta(hours=1)
    return f"{t1:%H:%M} to {end:%H:%M} (average AQI {avg:.0f})"

def fallback_summary(reading, group, cleanest):
    analyzer = HealthRiskAnalyzer()
    if reading.aqi is None:
        return "No air quality data is available right now, so no summary can be given."

    label, _= analyzer.band(reading.aqi)
    verdict = analyzer.outdoor_verdict(reading.aqi, group)
    advice = analyzer.protective_advice(reading, group)
    dominant = analyzer.dominant_pollutant(reading)
    best, worst, window = cleanest

    parts = [f"The air quality index is {reading.aqi:.0f} ({label}).", verdict.message]
    if dominant is not None:
        names = {"pm2_5": "PM2.5", "pm10": "PM10", "ozone": "ozone", "no2": "nitrogen dioxide"}
        parts.append(f"The main pollutant is {names[dominant]}.")
    if window is not None:
        parts.append("The cleanest time is " + format_window(window) + ".")
    parts.append(advice["Mask"])   
    parts.append(advice["Windows"]) 
        
    return" ".join(parts)




