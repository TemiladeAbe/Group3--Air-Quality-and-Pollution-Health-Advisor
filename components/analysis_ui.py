import tkinter as tk
from tkinter import ttk
from modules.analyzer import HealthRiskAnalyzer, cleanest_windows, format_window

class AnalysisFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.analyzer = HealthRiskAnalyzer()

        self.table = ttk.Treeview(self, columns=("group", "level", "message"),
                                  show="headings", height=4)
        for col, title in (("group", "Group"), ("level", "Verdict"),
                           ("message", "Advice")):
            self.table.heading(col, text=title)
        self.table.pack(fill="x", padx=10, pady=10)

        self.best_label = ttk.Label(self, text="Best time: -")
        self.best_label.pack(anchor="w", padx=10)
        self.worst_label = ttk.Label(self, text="Worst time: -")
        self.worst_label.pack(anchor="w", padx=10)

        self.advice_list = tk.Listbox(self, height=4)
        self.advice_list.pack(fill="x", padx=10, pady=10)

    def show(self, reading, hourly):
        self.table.delete(*self.table.get_children())
        for group, v in self.analyzer.all_verdicts(reading.aqi).items():
            self.table.insert("", "end", values=(group, f"{v.icon} {v.level}", v.message))

        best, worst, window = cleanest_windows(hourly, reading.timestamp)
        if best is None:
            self.best_label.config(text="Best time: No data")
            self.worst_label.config(text="Worst time: No data")
        else:
            best_t, best_r = best
            worst_t, worst_r = worst
            self.best_label.config(
                text=f"Best time: {best_t:%H:%M} (AQI {best_r.aqi:.0f}). "
                    f"Best 2-hour window: {format_window(window)}")
            self.worst_label.config(
                text=f"Worst time: {worst_t:%H:%M} (AQI {worst_r.aqi:.0f})")
            self.advice_list.delete(0, "end")
        for key, text in self.analyzer.protective_advice(
            reading, "General public").items():
            self.advice_list.insert("end", f"{key}: {text}")   
            self.table.column("message", width=450)        