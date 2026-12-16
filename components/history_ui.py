import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

from modules.storage import LocationHistoryStore, StorageError
from utils.validators import parse_datetime, ValidationError


def _get(item, key, default=None):
    """Read a field from a dict OR an object (so either store format works)."""
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


class FavouritesPanel(ttk.Frame):
    """Left-hand list of saved places.

    on_select(favourite_dict)  -> called when a favourite is clicked
    get_current()              -> returns dict(name, latitude, longitude, country)
                                  for the place on screen, or None
    on_change()                -> optional; called after add/remove
    """

    def __init__(self, parent, store, on_select, get_current, on_change=None):
        super().__init__(parent, padding=6)
        self.store = store
        self.on_select = on_select
        self.get_current = get_current
        self.on_change = on_change
        self.favs = []

        ttk.Label(self, text="Favourites").pack(anchor="w")
        self.listbox = tk.Listbox(self, height=14, exportselection=False)
        self.listbox.pack(fill="both", expand=True, pady=4)
        self.listbox.bind("<<ListboxSelect>>", self._clicked)

        ttk.Button(self, text="Save favourite", command=self.save_current).pack(fill="x")
        ttk.Button(self, text="Remove selected", command=self.remove_selected).pack(fill="x", pady=(4, 0))
        self.refresh()

    def refresh(self):
        try:
            self.favs = self.store.list_favorites()
        except StorageError as e:
            messagebox.showerror("Storage problem", str(e))
            self.favs = []
        self.listbox.delete(0, tk.END)
        for f in self.favs:
            self.listbox.insert(tk.END, _get(f, "name", "?"))

    def _clicked(self, _event=None):
        sel = self.listbox.curselection()
        if self:
            self.on_select(self.favs[sel[0]])

    def save_current(self):
        place = self.get_current()
        if not place:
            messagebox.showinfo("Nothing to save", "Check a location first, then save it.")
            return
        try:
            added = self.store.add_favorite(
                place["name"], place["latitude"], place["longitude"], place.get("country", ""))
        except StorageError as e:
            messagebox.showerror("Storage problem", str(e))
            return
        if not added:
            messagebox.showinfo("Already saved", f"{place['name']} is already a favourite.")
        self._changed()

    def remove_selected(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Pick one", "Select a favourite to remove first.")
            return
        name = _get(self.favs[sel[0]], "name")
        if messagebox.askyesno("Remove favourite", f"Remove {name}?"):
            try:
                self.store.remove_favorite(name)
            except StorageError as e:
                messagebox.showerror("Storage problem", str(e))
                return
            self._changed()

    def _changed(self):
        self.refresh()
        if self.on_change:
            self.on_change()
       


class TrendsTab(ttk.Frame):
    """Trends tab: pick saved location, optional start date, chart + table + CSV + advice."""
    PAD_L, PAD_R, PAD_T, PAD_B = 45, 15, 28, 30
    COLOURS = {"aqi": "#1f77b4", "pm2_5": "#e07b00", "pm10": "#2ca02c"}
    

    def __init__(self, parent, store):
        super().__init__(parent, padding=8)
        self.store = store
        self.readings = []

        # --- controls row ---
        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="Location:").pack(side="left")
        self.loc_var = tk.StringVar()
        self.combo = ttk.Combobox(top, textvariable=self.loc_var, state="readonly", width=28)
        self.combo.pack(side="left", padx=4)
        ttk.Label(top, text="Start date (YYYY-MM-DD):").pack(side="left", padx=(8, 0))
        self.start_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.start_var, width=12).pack(side="left", padx=4)
        ttk.Button(top, text="Show", command=self.show).pack(side="left", padx=4)
        ttk.Button(top, text="Export CSV", command=self.export).pack(side="left")

        # --- chart ---
        self.chart = tk.Canvas(self, height=220, bg="white", highlightthickness=1, highlightbackground="#999")
        self.chart.pack(fill="both", expand=True, pady=6)

        # --- table ---
        cols = ("timestamp", "aqi", "pm2_5", "pm10")
        self.table = ttk.Treeview(self, columns=cols, show="headings", height=6)
        for c, label in zip(cols, ("Time", "AQI", "PM2.5", "PM10")):
            self.table.heading(c, text=label)
            self.table.column(c, width=110, anchor="center")
        self.table.pack(fill="x")

        # --- past advice ---
        ttk.Label(self, text="Past advice").pack(anchor="w", pady=(6, 0))
        self.advice = tk.Text(self, height=4, wrap="word", state="disabled")
        self.advice.pack(fill="x")

        self.refresh_locations()

    # ---- helpers ----
    def refresh_locations(self):
        """Call this after saving a reading or favourite."""
        try:
            names = self.store.location_names()
        except StorageError as e:
            messagebox.showerror("Storage problem", str(e))
            names = []
        self.combo["values"] = names
        if names and self.loc_var.get() not in names:
            self.loc_var.set(names[0])

    def _since(self):
        text = self.start_var.get().strip()
        if not text:
            return None
        return parse_datetime(text)  # raises ValidationError

    # ---- actions ----
    def show(self):
        location = self.loc_var.get()
        if not location:
            messagebox.showinfo("No data", "No saved readings yet. Check a location first.")
            return
        try:
            since = self._since()
            self.readings = self.store.get_readings(location, since)
            adv = self.store.list_advisories(location)
        except ValidationError as e:
            messagebox.showerror("Invalid date", str(e))
            return
        except StorageError as e:
            messagebox.showerror("Storage problem", str(e))
            return
        self._draw_chart()
        self._fill_table()
        self._fill_advice(adv)

    def _draw_chart(self):
        c = self.chart
        c.delete("all")
        w = max(c.winfo_width(), 400)
        h = max(c.winfo_height(), 200)
        c.create_text(w / 2, 12, text="Air quality over time",
                      font=("TkDefaultFont", 10, "bold"))

        times = [datetime.fromisoformat(_get(r, "timestamp", ""))
                 for r in self.readings]
        series = {}
        for key in ("aqi", "pm2_5", "pm10"):
            series[key] = [(t, _get(r, key, None))
                           for t, r in zip(times, self.readings)
                           if _get(r, key, None) is not None]

        all_points = [p for pts in series.values() for p in pts]
        if not all_points:
            c.create_text(w / 2, h / 2, text="No readings in this range")
            return

        left, right = self.PAD_L, w - self.PAD_R
        top, bottom = self.PAD_T, h - self.PAD_B
        tmin = min(t for t, _ in all_points)
        tmax = max(t for t, _ in all_points)
        span = (tmax - tmin).total_seconds() or 1
        top_value = max(v for _, v in all_points) or 1

        def x_for(t):
            return left + (right - left) * (t - tmin).total_seconds() / span

        def y_for(v):
            return bottom - (bottom - top) * v / top_value

        c.create_line(left, top, left, bottom)
        c.create_line(left, bottom, right, bottom)
        for v in (0, top_value / 2, top_value):
            c.create_text(left - 6, y_for(v), text=f"{v:.0f}", anchor="e")
        c.create_text(left, bottom + 14, text=tmin.strftime("%d %b %H:%M"), anchor="w")
        c.create_text(right, bottom + 14, text=tmax.strftime("%d %b %H:%M"), anchor="e")

        names = (("aqi", "AQI"), ("pm2_5", "PM2.5"), ("pm10", "PM10"))
        for k, (key, label) in enumerate(names):
            colour = self.COLOURS[key]
            points = series[key]
            coords = []
            for t, v in points:
                coords.extend([x_for(t), y_for(v)])
            if len(points) >= 2:
                c.create_line(*coords, fill=colour, width=2)
            for t, v in points:
                x, y = x_for(t), y_for(v)
                c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=colour, outline=colour)
            x0 = right - 210 + k * 72
            c.create_rectangle(x0, 7, x0 + 10, 17, fill=colour, outline=colour)
            c.create_text(x0 + 14, 12, text=label, anchor="w")
    def _fill_table(self):
        self.table.delete(*self.table.get_children())
        for r in self.readings:
            row = [_get(r, k) for k in ("timestamp", "aqi", "pm2_5", "pm10")]
            self.table.insert("", tk.END, values=["—" if v is None else v for v in row])

    def _fill_advice(self, advisories):
        self.advice.config(state="normal")
        self.advice.delete("1.0", tk.END)
        if not advisories:
            self.advice.insert(tk.END, "No saved advice for this location yet.")
        for a in advisories[-5:]:
            when = _get(a, "timestamp", "")
            text = _get(a, "summary", None) or _get(a, "text", "")
            self.advice.insert(tk.END, f"[{when}] {text}\n")
        self.advice.config(state="disabled")

    def export(self):
        location = self.loc_var.get()
        if not location:
            messagebox.showinfo("Nothing to export", "Pick a saved location first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
            initialfile="air_quality_history.csv")
        if not path:
            return  # user cancelled
        try:
            self.store.export_csv(path, location)
        except StorageError as e:
            messagebox.showerror("Export failed", str(e))
            return
        messagebox.showinfo("Exported", f"Saved to {path}")