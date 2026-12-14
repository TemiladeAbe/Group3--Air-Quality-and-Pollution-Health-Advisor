import threading
import tkinter as tk
from tkinter import ttk, messagebox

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
        self.chart = tk.Canvas(self, width=700, height=280, bg="white", highlightthickness=1, highlightbackground="#999")
        self.chart.grid(row=3, column=0, columnspan=5, sticky="nsew")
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

    CHART_W, CHART_H = 700, 240
    PAD_L, PAD_R, PAD_T, PAD_B = 50, 20, 30, 40

    def _draw_chart(self, name1, hourly1, name2, hourly2):
        c = self.chart
        c.delete("all")
        c.create_text(self.CHART_W / 2, 12, text="Hourly AQI forecast",
                      font=("TkDefaultFont", 10, "bold"))

        labels1, y1 = hourly_series(hourly1)
        labels2, y2 = hourly_series(hourly2)
        all_values = y1 + y2
        if not all_values:
            c.create_text(self.CHART_W / 2, self.CHART_H / 2,
                          text="No forecast data available")
            return

        lo, hi = min(all_values), max(all_values)
        if hi == lo:
            hi = lo + 1          # a flat line must not divide by zero

        left, right = self.PAD_L, self.CHART_W - self.PAD_R
        top, bottom = self.PAD_T, self.CHART_H - self.PAD_B
        n = max(len(y1), len(y2))

        def x_for(i):
            return left if n == 1 else left + (right - left) * i / (n - 1)

        def y_for(v):
            return bottom - (bottom - top) * (v - lo) / (hi - lo)

        c.create_line(left, top, left, bottom)        # y axis
        c.create_line(left, bottom, right, bottom)    # x axis
        for v in (lo, (lo + hi) / 2, hi):
            c.create_text(left - 6, y_for(v), text=f"{v:.0f}", anchor="e")
            colours = ("#1f77b4", "#e07b00")
        for series, colour in ((y1, colours[0]), (y2, colours[1])):
            points = []
            for i, v in enumerate(series):
                points.extend([x_for(i), y_for(v)])
            if len(series) >= 2:
                c.create_line(*points, fill=colour, width=2)
            for i, v in enumerate(series):
                x, y = x_for(i), y_for(v)
                c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=colour, outline=colour)

        labels = labels1 if len(labels1) >= len(labels2) else labels2
        step = max(1, len(labels) // 8)
        for i in range(0, len(labels), step):
            c.create_text(x_for(i), bottom + 14, text=labels[i], angle=45)

        for k, (name, colour) in enumerate(((name1, colours[0]), (name2, colours[1]))):
            x0 = 12 + k * 130
            c.create_rectangle(x0, 7, x0 + 10, 17, fill=colour, outline=colour)
            c.create_text(x0 + 14, 12, text=name, anchor="w")