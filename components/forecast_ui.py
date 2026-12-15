import tkinter as tk
from datetime import datetime
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure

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

PRETTY = {
    "aqi": "AQI", "pm2_5": "PM2.5", "pm10": "PM10",
    "ozone": "Ozone", "no2": "NO₂", "so2": "SO₂", "co": "CO",
}


def aqi_category(aqi):
    """Return (category name, colour) for an AQI value."""
    if aqi is None:
        return "No data", "#808080"
    for limit, name, colour in AQI_BANDS:
        if aqi <= limit:
            return name, colour


def fmt(value):
    """Show a number with one decimal, or a dash when it is missing."""
    return "—" if value is None else f"{value:.1f}"


def _series(readings, field):
    # None becomes nan, so matplotlib leaves a gap instead of crashing
    return [
        getattr(r, field) if getattr(r, field) is not None else float("nan")
        for r in readings
    ]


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

        self.figure = Figure(figsize=(7, 3.4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().grid(row=4, column=0, sticky="nsew")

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
        self.figure.clear()
        if not self.hourly:
            self.figure.text(0.5, 0.5, "No forecast data", ha="center")
            self.canvas.draw_idle()
            return

        times = [datetime.fromisoformat(r.timestamp) for r in self.hourly]
        count = 2 if self.show_pollutants.get() else 1
        axes = self.figure.subplots(count, 1, sharex=True, squeeze=False)[:, 0]

        axes[0].plot(times, _series(self.hourly, "aqi"), color="#8a3fa0")
        axes[0].set_title("Hourly AQI forecast", fontsize=10)
        axes[0].set_ylabel("AQI")
        axes[0].grid(alpha=0.3)

        if count == 2:
            for field, name in POLLUTANTS:
                axes[1].plot(times, _series(self.hourly, field), label=name)
            axes[1].set_title("Pollutant forecasts", fontsize=10)
            axes[1].set_ylabel("µg/m³")
            axes[1].legend(fontsize=8, ncol=4)
            axes[1].grid(alpha=0.3)

        axes[-1].xaxis.set_major_formatter(DateFormatter("%a %H:%M"))
        axes[-1].tick_params(axis="x", labelrotation=30, labelsize=8)
        self.figure.tight_layout()
        self.canvas.draw_idle()