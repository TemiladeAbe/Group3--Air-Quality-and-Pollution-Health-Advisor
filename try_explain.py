import tkinter as tk
from types import SimpleNamespace
from components.explain_button import attach_explain_button
from modules.advisor import GeminiAdvisor

class BrokenAdvisor:
    def explain(self, *a):
        raise RuntimeError("boom")
root = tk.Tk()
reading = SimpleNamespace(location="Abuja", timestamp="2026-11-03T14:00", aqi=120, pm2_5=45.0,pm10=80.0, ozone=None, no2=20.0)
ctx = {"reading": reading, "group": "Children", "verdict_text": "Caution", "cleanest_text": "18:00", "cleanest": None}

btn = attach_explain_button(
    root, root, GeminiAdvisor(api_key=""), lambda: ctx,
    lambda t: print("SHOWN:", t),
    lambda r, g, c: f"fallback for {g}",
    lambda *a: print("SAVED:", a))
btn.pack(padx=40, pady=40)
root.mainloop()