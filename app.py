import threading
import tkinter as tk
from tkinter import messagebox, ttk
from modules.storage import LocationHistoryStore
from components.analysis_ui import AnalysisFrame
from components.history_ui import TrendsTab
from components.forecast_ui import ForecastPanel
from modules.air_quality import (
    AirQualityClient,
    AirQualityError,
    LocationUnavailableError,
    NetworkError,
)
from utils.validators import ValidationError


class CheckFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=12)
        self.client = AirQualityClient()
        self.current = None  # latest reading, for other features to use
        self.hourly = []
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)

        ttk.Label(self, text="City or coordinates:").grid(row=0, column=0, sticky="w")
        self.entry = ttk.Entry(self, width=35)
        self.entry.grid(row=0, column=1, padx=8, sticky="w")
        self.entry.bind("<Return>", lambda event: self.lookup())

        self.button = ttk.Button(self, text="Check air quality", command=self.lookup)
        self.button.grid(row=0, column=2)

        self.result = ttk.Label(self, text="")
        self.result.grid(row=1, column=0, columnspan=3, sticky="w", pady=10)

        self.forecast = ForecastPanel(self)
        self.forecast.grid(row=2, column=0, columnspan=3, sticky="nsew")

    def lookup(self):
        if str(self.button["state"]) == "disabled":
            return  # a search is already running
        text = self.entry.get()
        self.button.config(state="disabled")
        self.result.config(text="Searching...")
        threading.Thread(target=self._search, args=(text,), daemon=True).start()

    def _search(self, text):
        # runs in the background so the window does not freeze
        try:
            place = self.client.resolve(text)
            current, hourly = self.client.fetch(place)
        except Exception as error:
            self.after(0, self.show_error, error)
        else:
            self.after(0, self.show_result, place, current, hourly)

    def show_result(self, place, current, hourly):
        self.button.config(state="normal")
        self.current, self.hourly = current, hourly
        when = current.timestamp.replace("T", " ")
        self.result.config(
            text=f"{place.name}  ({place.latitude:.2f}, {place.longitude:.2f})"
                 f"   as of {when}"
        )
        self.forecast.show(current, hourly)

    def show_error(self, error):
        self.button.config(state="normal")
        self.result.config(text="")
        if isinstance(error, ValidationError):
            messagebox.showwarning("Check your input", str(error))
        elif isinstance(error, LocationUnavailableError):
            messagebox.showwarning("Location not found", str(error))
        elif isinstance(error, NetworkError):
            messagebox.showerror("Network problem", str(error))
        elif isinstance(error, AirQualityError):
            messagebox.showerror("Service problem", str(error))
        else:
            messagebox.showerror("Error", "Something went wrong. Please try again.")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Air Quality Advisor")
        self.geometry("900x650")
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)
        notebook.add(CheckFrame(notebook), text="Check")
        self.store = LocationHistoryStore()
        notebook.add(AnalysisFrame(notebook), text="Analysis")
        notebook.add(TrendsTab(notebook, self.store), text="Trends")


if __name__ == "__main__":
    App().mainloop()