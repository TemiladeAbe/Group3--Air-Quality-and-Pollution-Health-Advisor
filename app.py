import threading
import tkinter as tk
from tkinter import messagebox, ttk
from components.compare_tab import CompareTab
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()
from components.explain_button import attach_explain_button
from modules.advisor import GeminiAdvisor
from modules.analyzer import fallback_summary
from dataclasses import asdict, is_dataclass
from modules.storage import LocationHistoryStore
from components.analysis_ui import AnalysisFrame
from components.forecast_ui import ForecastPanel
from components.history_ui import TrendsTab
from modules.air_quality import (
    AirQualityClient,
    AirQualityError,
    LocationUnavailableError,
    NetworkError,
)
from modules.storage import LocationHistoryStore, StorageError
from utils.validators import ValidationError


class CheckFrame(ttk.Frame):
    def __init__(self, parent, on_result=None):
        super().__init__(parent, padding=12)
        self.on_result=on_result
        self.client = AirQualityClient()
        self.on_result = on_result  # called after every successful search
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
        if self.on_result:
            self.on_result(place, current, hourly)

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
        self.store = LocationHistoryStore()
        self.client = AirQualityClient()

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.check = CheckFrame(notebook, self.on_result)
        self.analysis = AnalysisFrame(notebook)
        self.trends = TrendsTab(notebook, self.store)
        notebook.add(self.check, text="Check")
        notebook.add(self.analysis, text="Analysis")
        notebook.add(CompareTab(notebook, self.fetch_location_data), text="Compare")
        notebook.add(self.trends, text="Trends")
        explain_tab = ttk.Frame(notebook, padding=12)
        notebook.add(explain_tab, text="AI Explain")
        explain_tab.columnconfigure(1, weight=1)
        explain_tab.rowconfigure(2, weight=1)

        self.group_var = tk.StringVar(value="General public")
        ttk.Label(explain_tab, text="Explain for:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            explain_tab, textvariable=self.group_var, state="readonly",
            values=["General public", "Children", "Older adults", "Asthma / respiratory"],
        ).grid(row=0, column=1, padx=8, sticky="w")

        self.explain_box = tk.Text(explain_tab, wrap="word", height=18, state="disabled")
        self.explain_box.grid(row=2, column=0, columnspan=3, sticky="nsew", pady=8)

        btn = attach_explain_button(
            parent=explain_tab,
            root=self,
            advisor=GeminiAdvisor(),
            get_context=self.get_explain_context,
            on_display_result=self.show_explanation,
            fallback_summary=fallback_summary,
            save_advisory=self.save_advisory,
        )
        btn.grid(row=1, column=0, columnspan=2, sticky="w", pady=8)

        # refresh the location list whenever the user opens a tab
        notebook.bind("<<NotebookTabChanged>>", lambda e: self.trends.refresh_locations())

    def on_result(self, place, current, hourly):
        """After each search: feed Analysis, then save the reading to history."""
        try:
            self.analysis.show(current, hourly)
        except Exception as error:
            messagebox.showwarning("Analysis unavailable", str(error))
        try:
            self.store.add_reading(current.location, current.to_dict())
        except StorageError as error:
            messagebox.showwarning("History not saved", str(error))
        self.trends.refresh_locations()

    def fetch_location_data(self, text, group):
        place = self.client.resolve(text)
        current, hourly = self.client.fetch(place)
        return {"name": place.name, "reading": current, "hourly": hourly}

    def get_explain_context(self):
        return {"reading": self.check.current, "group": self.group_var.get()}

    def show_explanation(self, text):
        self.explain_box.config(state="normal")
        self.explain_box.delete("1.0", "end")
        self.explain_box.insert("1.0", text)
        self.explain_box.config(state="disabled")

    def save_advisory(self, location, group, text, source):
        self.store.add_advisory(location, f"[{group}] {text}")
        self.store.save()


if __name__ == "__main__":
    App().mainloop()
