import tkinter as tk
from datetime import datetime
from tkinter import ttk

# US AQI bands: (highest value in the band, category, colour)
AQI_BANDS = [
    (50, "Good", "#2e9e4f"),
    (100, "Moderate", "#c9a000"),
    (150, "Unhealthy for Sensitive Groups", "#f07d1a"),
    (200, "Unhealthy", "#d6372b"),
    (300, "Very Unhealthy", "#8a3fa0"),
    (float("inf"), "Hazardous", "#7a1f2e"),
]

POLLUTANTS = [("pm2_5", "PM2.5"), ("pm10", "PM10"), ("ozone", "Ozone"), ("no2", "NO₂")]

LINE_COLOURS = {
    "pm2_5": "#1f77b4", "pm10": "#ff7f0e", "ozone": "#2ca02c", "no2": "#d62728",
}

PRETTY = {
    "aqi": "AQI", "pm2_5": "PM2.5", "pm10": "PM10",
    "ozone": "Ozone", "no2": "NO₂", "so2": "SO₂", "co": "CO",
}

PAD_L, PAD_R = 52, 16


def aqi_category(aqi):
    """Return (category name, colour) for an AQI value."""
    if aqi is None:
        return "No data", "#808080"
    for limit, name, colour in AQI_BANDS:
        if aqi <= limit:
            return name, colour
    return "Hazardous", "#7a1f2e"    


def fmt(value):
    """Show a number with one decimal, or a dash when it is missing."""
    return "—" if value is None else f"{value:.1f}"


def _series(readings, field):
    # missing values stay None, so the line is drawn with a gap
    return [getattr(r, field) for r in readings]


class ForecastPanel(ttk.Frame):
    """AQI, four pollutant labels, a missing-data note and the forecast charts."""

    def __init__(self, parent):
        super().__init__(parent)
        self.hourly = []
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.aqi_label = tk.Label(
            top, text="AQI —", font=("Segoe UI", 20, "bold"),
            fg="white", bg="#808080", padx=16, pady=6,
        )
        self.aqi_label.grid(row=0, column=0)
        self.category_label = ttk.Label(top, text="", font=("Segoe UI", 12))
        self.category_label.grid(row=0, column=1, padx=12)

        row = ttk.Frame(self)
        row.grid(row=1, column=0, sticky="w")
        self.pollutant_vars = {}
        for col, (field, name) in enumerate(POLLUTANTS):
            var = tk.StringVar(value=f"{name}: —")
            ttk.Label(row, textvariable=var).grid(row=0, column=col, padx=(0, 18))
            self.pollutant_vars[field] = (name, var)

        self.note = ttk.Label(self, text="")
        self.note.grid(row=2, column=0, sticky="w", pady=4)

        self.show_pollutants = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            self, text="Show pollutant forecasts",
            variable=self.show_pollutants, command=self.draw_charts,
        ).grid(row=3, column=0, sticky="w")

        self.canvas = tk.Canvas(self, bg="white", highlightthickness=0, height=300)
        self.canvas.grid(row=4, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda event: self.draw_charts())

    def show(self, current, hourly):
        category, colour = aqi_category(current.aqi)
        self.aqi_label.config(text=f"AQI {fmt(current.aqi)}", bg=colour)
        self.category_label.config(text=category)

        for field, (name, var) in self.pollutant_vars.items():
            var.set(f"{name}: {fmt(getattr(current, field))} µg/m³"
                    if getattr(current, field) is not None else f"{name}: —")

        if current.missing:
            names = ", ".join(PRETTY[f] for f in current.missing)
            self.note.config(text=f"Missing data: {names}")
        else:
            self.note.config(text="All pollutant data is available.")

        self.hourly = hourly
        self.draw_charts()

    def draw_charts(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50 or h < 50:
            return  # window not laid out yet
        if not self.hourly:
            c.create_text(w / 2, h / 2, text="No forecast data")
            return

        times = [datetime.fromisoformat(r.timestamp) for r in self.hourly]
        panels = [("Hourly AQI forecast", [("AQI", "aqi", "#8a3fa0")])]
        if self.show_pollutants.get():
            panels.append((
                "Pollutant forecasts (µg/m³)",
                [(name, field, LINE_COLOURS[field]) for field, name in POLLUTANTS],
            ))

        band = h / len(panels)
        for i, (title, lines) in enumerate(panels):
            self._draw_panel(times, title, lines, i * band, (i + 1) * band,
                             w, i == len(panels) - 1)

    def _draw_panel(self, times, title, lines, y0, y1, w, is_last):
        c = self.canvas
        left, right = PAD_L, w - PAD_R
        top = y0 + 26
        bottom = y1 - (36 if is_last else 10)
        if bottom - top < 30:
            return

        data = [(label, _series(self.hourly, field), colour)
                for label, field, colour in lines]
        values = [v for _, series, _ in data for v in series if v is not None]
        c.create_text(w / 2, y0 + 12, text=title, font=("Segoe UI", 10, "bold"))
        if not values:
            c.create_text(w / 2, (top + bottom) / 2, text="No data")
            return

        lo, hi = min(values), max(values)
        if hi == lo:
            hi = lo + 1
        pad = (hi - lo) * 0.08
        lo, hi = lo - pad, hi + pad

        t0 = times[0]
        span = (times[-1] - t0).total_seconds() or 1

        def x_for(t):
            return left + (right - left) * (t - t0).total_seconds() / span

        def y_for(v):
            return bottom - (bottom - top) * (v - lo) / (hi - lo)

        # horizontal grid lines with value labels
        for k in range(5):
            v = lo + (hi - lo) * k / 4
            y = y_for(v)
            c.create_line(left, y, right, y, fill="#e3e3e3")
            label = f"{v:.0f}" if hi - lo >= 5 else f"{v:.1f}"
            c.create_text(left - 6, y, text=label, anchor="e", font=("Segoe UI", 8))

        # vertical grid lines every 12 hours, time labels on the bottom panel
        for t in times:
            if t.hour % 12 == 0 and t.minute == 0:
                x = x_for(t)
                c.create_line(x, top, x, bottom, fill="#e3e3e3")
                if is_last:
                    c.create_text(x, bottom + 6, text=t.strftime("%a %H:%M"),
                                  anchor="n", font=("Segoe UI", 8))

        c.create_rectangle(left, top, right, bottom, outline="#888")

        # data lines, broken wherever a value is missing
        for label, series, colour in data:
            run = []
            for t, v in zip(times, series):
                if v is None:
                    if len(run) >= 4:
                        c.create_line(*run, fill=colour, width=2)
                    run = []
                else:
                    run += [x_for(t), y_for(v)]
            if len(run) >= 4:
                c.create_line(*run, fill=colour, width=2)

        # legend for the multi-line panel
        if len(data) > 1:
            x = left + 8
            for label, _, colour in data:
                c.create_rectangle(x, top + 6, x + 10, top + 14,
                                   fill=colour, outline=colour)
                c.create_text(x + 14, top + 10, text=label, anchor="w",
                              font=("Segoe UI", 8))
                x += 70