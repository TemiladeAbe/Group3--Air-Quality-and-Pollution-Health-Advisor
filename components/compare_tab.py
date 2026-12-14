import threading
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from modules.compare import compute_comparison_sentence, hourly_series


class CompareTab(ttk.Frame):
    def __init__(self, master, fetch_location_data):
        super().__init__(master, padding=10)
        self.fetch_location_data = fetch_location_data

        self.loc1_var = tk.StringVar()
        self.loc2_var = tk.StringVar()

        ttk.Label(self, text="Place 1:").grid(row=0, column=0)
        ttk.Entry(self, textvariable=self.loc1_var).grid(row=0, column=1)
        ttk.Label(self, text="Place 2:").grid(row=0, column=2)
        ttk.Entry(self, textvariable=self.loc2_var).grid(row=0, column=3)
        self.compare_btn = ttk.Button(self, text="Compare", command=self._run_compare)
        self.compare_btn.grid(row=0, column=4)

        self.summary_var = tk.StringVar(value="Enter two places and click Compare.")
        ttk.Label(self, textvariable=self.summary_var).grid(row=1, column=0, columnspan=5)

        self.tree = ttk.Treeview(self, columns=("metric", "p1", "p2"), show="headings")
        self.tree.heading("metric", text="Metric")
        self.tree.heading("p1", text="Place 1")
        self.tree.heading("p2", text="Place 2")
        self.tree.grid(row=2, column=0, columnspan=5)
        self.figure = Figure(figsize=(7, 3), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().grid(row=3, column=0, columnspan=5, sticky="nsew")
    def _run_compare(self):
        place1 = self.loc1_var.get().strip()
        place2 = self.loc2_var.get().strip()
        if not place1 or not place2:
            messagebox.showwarning("Missing input", "Please enter both places.")
            return
        group = "General public"
        self.compare_btn.configure(state="disabled", text="Comparing...")

        def _worker():
            data1 = data2 = None
            error = None
            try:
                data1 = self.fetch_location_data(place1, group)
                data2 = self.fetch_location_data(place2, group)
            except Exception as exc:
                error = str(exc) or "Could not compare these places."

            def _done():
                self.compare_btn.configure(state= "normal", text="Compare")
                if error:
                    messagebox.showerror("Comparison problem", error)
                else:
                    self.render_comparison(data1, data2)

            self.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def render_comparison(self, data1, data2):
        r1, r2 = data1["reading"], data2["reading"]
        self.tree.heading("p1", text=data1["name"])
        self.tree.heading("p2", text=data2["name"])
        self.tree.delete(*self.tree.get_children())

        rows = [("AQI", "aqi"), ("PM2.5", "pm2_5"), ("PM10", "pm10"),
                ("Ozone", "ozone"), ("NO₂", "no2")]
        for label, attr in rows:
            v1 = getattr(r1, attr, None)
            v2 = getattr(r2, attr, None)
            self.tree.insert("", "end", values=(label,
                "—" if v1 is None else v1,
                "—" if v2 is None else v2))
        for label, key in [("Category", "category"), ("Verdict", "verdict")]:
            self.tree.insert("", "end", values=(label,
                data1.get(key, "—"), data2.get(key, "—")))

        self.summary_var.set(compute_comparison_sentence(
            data1["name"], r1.aqi, data2["name"], r2.aqi))

        self._draw_chart(data1["name"], data1.get("hourly"),
                         data2["name"], data2.get("hourly"))

    def _draw_chart(self, name1, hourly1, name2, hourly2):
        self.ax.clear()
        self.ax.set_title("Hourly AQI forecast")
        self.ax.set_xlabel("Hour")
        self.ax.set_ylabel("AQI")

        labels1, y1 = hourly_series(hourly1)
        labels2, y2 = hourly_series(hourly2)

        if y1:
            self.ax.plot(range(len(y1)), y1, marker="o", label=name1)
        if y2:
            self.ax.plot(range(len(y2)), y2, marker="s", label=name2)

        labels = labels1 if len(labels1) >= len(labels2) else labels2
        if labels:
            step = max(1, len(labels) // 8)
            self.ax.set_xticks(range(0, len(labels), step))
            self.ax.set_xticklabels(labels[::step], rotation=45)
        if y1 or y2:
            self.ax.legend()

        self.figure.tight_layout()
        self.canvas.draw()                                        

       