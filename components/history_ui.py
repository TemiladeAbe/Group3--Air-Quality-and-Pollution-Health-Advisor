import tkinter as tk
from collections.abc import Callable, Mapping
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from typing import Protocol, TypedDict, TypeVar, cast, overload

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from modules.storage import StorageError
from utils.validators import parse_datetime, ValidationError


T = TypeVar("T")


@overload
def _get(item: object, key: str) -> object | None:
    ...


@overload
def _get(item: object, key: str, default: T) -> T:
    ...


def _get(item: object, key: str, default: object | None = None) -> object | None:
    """Read a field from a dict OR an object (so either store format works)."""
    if isinstance(item, Mapping):
        mapping = cast(Mapping[str, object], item)
        return mapping.get(key, default)
    return cast(object | None, getattr(item, key, default))


class Place(TypedDict):
    name: str
    latitude: float
    longitude: float
    country: str


class ListboxSelection(Protocol):
    def curselection(self) -> tuple[int, ...]:
        ...


class FavouriteStore(Protocol):
    def list_favorites(self) -> list[object]:
        ...

    def add_favorite(
        self, name: str, latitude: float, longitude: float, country: str
    ) -> bool:
        ...

    def remove_favorite(self, name: str) -> None:
        ...


class TrendsStore(Protocol):
    def location_names(self) -> list[str]:
        ...

    def get_readings(
        self, location: str, since: datetime | None
    ) -> list[object]:
        ...

    def list_advisories(self, location: str) -> list[object]:
        ...

    def export_csv(self, path: str, location: str) -> None:
        ...


class ChartAxes(Protocol):
    transAxes: object

    def clear(self) -> None:
        ...

    def plot(self, *args: object, **kwargs: object) -> object:
        ...

    def legend(self) -> object:
        ...

    def text(
        self, x: float, y: float, s: str, **kwargs: object
    ) -> object:
        ...

    def set_title(self, label: str) -> object:
        ...


def _selected_indices(listbox: tk.Listbox) -> tuple[int, ...]:
    selection = cast(ListboxSelection, cast(object, listbox))
    return selection.curselection()


class FavouritesPanel(ttk.Frame):
    """Left-hand list of saved places.

    on_select(favourite_dict)  -> called when a favourite is clicked
    get_current()              -> returns dict(name, latitude, longitude, country)
                                  for the place on screen, or None
    on_change()                -> optional; called after add/remove
    """

    def __init__(
        self,
        parent: tk.Misc,
        store: FavouriteStore,
        on_select: Callable[[object], None],
        get_current: Callable[[], Place | None],
        on_change: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, padding=6)
        self.store: FavouriteStore = store
        self.on_select: Callable[[object], None] = on_select
        self.get_current: Callable[[], Place | None] = get_current
        self.on_change: Callable[[], None] | None = on_change
        self.favs: list[object] = []

        ttk.Label(self, text="Favourites").pack(anchor="w")
        self.listbox: tk.Listbox = tk.Listbox(
            self, height=14, exportselection=False
        )
        self.listbox.pack(fill="both", expand=True, pady=4)
        _ = self.listbox.bind("<<ListboxSelect>>", self._clicked)

        ttk.Button(self, text="Save favourite", command=self.save_current).pack(fill="x")
        ttk.Button(self, text="Remove selected", command=self.remove_selected).pack(fill="x", pady=(4, 0))
        self.refresh()

    def refresh(self) -> None:
        try:
            self.favs = self.store.list_favorites()
        except StorageError as e:
            _ = messagebox.showerror("Storage problem", str(e))
            self.favs = []
        _ = self.listbox.delete(0, tk.END)
        for f in self.favs:
            _ = self.listbox.insert(tk.END, _get(f, "name", "?"))

    def _clicked(self, _event: object | None = None) -> None:
        del _event
        sel = _selected_indices(self.listbox)
        if sel:
            self.on_select(self.favs[sel[0]])

    def save_current(self) -> None:
        place = self.get_current()
        if not place:
            _ = messagebox.showinfo(
                "Nothing to save", "Check a location first, then save it."
            )
            return
        try:
            added = self.store.add_favorite(
                place["name"], place["latitude"], place["longitude"], place.get("country", ""))
        except StorageError as e:
            _ = messagebox.showerror("Storage problem", str(e))
            return
        if not added:
            _ = messagebox.showinfo(
                "Already saved", f"{place['name']} is already a favourite."
            )
        self._changed()

    def remove_selected(self) -> None:
        sel = _selected_indices(self.listbox)
        if not sel:
            _ = messagebox.showinfo(
                "Pick one", "Select a favourite to remove first."
            )
            return
        name = _get(self.favs[sel[0]], "name", "")
        if messagebox.askyesno("Remove favourite", f"Remove {name}?"):
            try:
                self.store.remove_favorite(name)
            except StorageError as e:
                _ = messagebox.showerror("Storage problem", str(e))
                return
            self._changed()

    def _changed(self) -> None:
        self.refresh()
        if self.on_change:
            self.on_change()


class TrendsTab(ttk.Frame):
    """Trends tab: pick saved location, optional start date, chart + table + CSV + advice."""

    def __init__(self, parent: tk.Misc, store: TrendsStore) -> None:
        super().__init__(parent, padding=8)
        self.store: TrendsStore = store
        self.readings: list[object] = []

        # --- controls row ---
        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="Location:").pack(side="left")
        self.loc_var: tk.StringVar = tk.StringVar()
        self.combo: ttk.Combobox = ttk.Combobox(
            top, textvariable=self.loc_var, state="readonly", width=28
        )
        self.combo.pack(side="left", padx=4)
        ttk.Label(top, text="Start date (YYYY-MM-DD):").pack(side="left", padx=(8, 0))
        self.start_var: tk.StringVar = tk.StringVar()
        ttk.Entry(top, textvariable=self.start_var, width=12).pack(side="left", padx=4)
        ttk.Button(top, text="Show", command=self.show).pack(side="left", padx=4)
        ttk.Button(top, text="Export CSV", command=self.export).pack(side="left")

        # --- chart ---
        self.fig: Figure = Figure(figsize=(6, 2.6), dpi=100)
        self.ax: ChartAxes = cast(
            ChartAxes, cast(object, self.fig.add_subplot(111))
        )
        self.canvas: FigureCanvasTkAgg = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=6)

        # --- table ---
        cols = ("timestamp", "aqi", "pm2_5", "pm10")
        self.table: ttk.Treeview = ttk.Treeview(
            self, columns=cols, show="headings", height=6
        )
        for c, label in zip(cols, ("Time", "AQI", "PM2.5", "PM10")):
            _ = self.table.heading(c, text=label)
            _ = self.table.column(c, width=110, anchor="center")
        self.table.pack(fill="x")

        # --- past advice ---
        ttk.Label(self, text="Past advice").pack(anchor="w", pady=(6, 0))
        self.advice: tk.Text = tk.Text(
            self, height=4, wrap="word", state="disabled"
        )
        self.advice.pack(fill="x")

        self.refresh_locations()

    # ---- helpers ----
    def refresh_locations(self) -> None:
        """Call this after saving a reading or favourite."""
        try:
            names = self.store.location_names()
        except StorageError as e:
            _ = messagebox.showerror("Storage problem", str(e))
            names = []
        self.combo["values"] = names
        if names and self.loc_var.get() not in names:
            self.loc_var.set(names[0])

    def _since(self) -> datetime | None:
        text: str = self.start_var.get().strip()
        if not text:
            return None
        return parse_datetime(text)  # raises ValidationError

    # ---- actions ----
    def show(self) -> None:
        location: str = self.loc_var.get()
        if not location:
            _ = messagebox.showinfo(
                "No data", "No saved readings yet. Check a location first."
            )
            return
        try:
            since = self._since()
            self.readings = self.store.get_readings(location, since)
            adv = self.store.list_advisories(location)
        except ValidationError as e:
            _ = messagebox.showerror("Invalid date", str(e))
            return
        except StorageError as e:
            _ = messagebox.showerror("Storage problem", str(e))
            return
        self._draw_chart()
        self._fill_table()
        self._fill_advice(adv)

    def _draw_chart(self) -> None:
        self.ax.clear()
        times: list[datetime] = [
            datetime.fromisoformat(_get(r, "timestamp", ""))
            for r in self.readings
        ]
        for key, label in (("aqi", "AQI"), ("pm2_5", "PM2.5"), ("pm10", "PM10")):
            pts = [(t, _get(r, key)) for t, r in zip(times, self.readings) if _get(r, key) is not None]
            if pts:
                xs, ys = zip(*pts)
                _ = self.ax.plot(xs, ys, marker="o", label=label)
        if self.readings:
            _ = self.ax.legend()
        else:
            _ = self.ax.text(
                0.5,
                0.5,
                "No readings in this range",
                ha="center",
                va="center",
                transform=self.ax.transAxes,
            )
        _ = self.ax.set_title("Air quality over time")
        self.fig.autofmt_xdate()
        self.canvas.draw()

    def _fill_table(self) -> None:
        self.table.delete(*self.table.get_children())
        for r in self.readings:
            row = [_get(r, k) for k in ("timestamp", "aqi", "pm2_5", "pm10")]
            _ = self.table.insert("", tk.END, values=["—" if v is None else v for v in row])

    def _fill_advice(self, advisories: list[object]) -> None:
        _ = self.advice.config(state="normal")
        _ = self.advice.delete("1.0", tk.END)
        if not advisories:
            _ = self.advice.insert(
                tk.END, "No saved advice for this location yet."
            )
        for a in advisories[-5:]:
            when = _get(a, "timestamp", "")
            text = _get(a, "summary", None) or _get(a, "text", "")
            _ = self.advice.insert(tk.END, f"[{when}] {text}\n")
        _ = self.advice.config(state="disabled")

    def export(self) -> None:
        location: str = self.loc_var.get()
        if not location:
            _ = messagebox.showinfo(
                "Nothing to export", "Pick a saved location first."
            )
            return
        path: str = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
            initialfile="air_quality_history.csv")
        if not path:
            return  # user cancelled
        try:
            self.store.export_csv(path, location)
        except StorageError as e:
            _ = messagebox.showerror("Export failed", str(e))
            return
        _ = messagebox.showinfo("Exported", f"Saved to {path}")