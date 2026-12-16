import tkinter as tk
import time
from types import SimpleNamespace
from components.compare_tab import CompareTab

time.sleep(2)

def fake_fetch(place, group):
    if place == "Boom":
        raise ValueError("Could not find Boom.")
    base = {"Lagos": 80, "Abuja": 120}.get(place)
    r = SimpleNamespace(aqi=base, pm2_5=20.0, pm10=40.0, ozone=None, no2=15.0)
    hourly = [SimpleNamespace(timestamp=f"2026-11-03T{h:02d}:00",
                              aqi=None if base is None else base + h)
              for h in range(8, 20)]
    return {"name": place, "reading": r, "hourly": hourly,
            "category": "Moderate", "verdict": "Caution outdoors"}

root = tk.Tk()
CompareTab(root, fake_fetch).pack(fill="both", expand=True)
root.mainloop()