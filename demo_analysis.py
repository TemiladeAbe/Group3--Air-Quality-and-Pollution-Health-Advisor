import tkinter as tk
from types import SimpleNamespace
from components.analysis_ui import AnalysisFrame

root = tk.Tk()
frame = AnalysisFrame(root)
frame.pack(fill="both", expand=True)

data = [(14, 120), (15, 110), (16, 95), (17, 80), (18, 70), (19, 85)]
hourly = [SimpleNamespace(timestamp=f"2026-11-03T{h:02d}:00", aqi=a)
          for h, a in data]
reading = SimpleNamespace(timestamp="2026-11-03T14:00", aqi=80,
                          pm2_5=45.0, pm10=80.0, ozone=60.0, no2=20.0)
frame.show(reading, hourly)
root.mainloop() 