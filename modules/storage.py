import csv
import json
from datetime import datetime
from pathlib import Path

class StorageError(Exception):
    """Raised when reading or writing the history files falls"""

class LocationHistoryStore:
    def __init__(self, path="data/history.json"):
        self.path = Path(path)
        self.data = {"favorites": [], "readings": [], "advisories": []}
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for key in ("favorites", "readings", "advisories"):
                self.data[key] = loaded.get(key, [])
        except (FileNotFoundError, json.JSONDecodeError):
            pass

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except OSError as e:
            raise StorageError(f"Could not save history: {e}") from e

    # favorites
    def list_favorites(self):
        return list(self.data["favorites"])

    def add_favorite(self, name, latitude=None, longitude=None):
        if any(f["name"] == name for f in self.data["favorites"]):
            return False
        self.data["favorites"].append(
            {"name": name, "latitude": latitude, "longitude": longitude})
        self.save()
        return True

    def remove_favorite(self, name):
        before = len(self.data["favorites"])
        self.data["favorites"] = [
            f for f in self.data["favorites"] if f["name"] != name]
        self.save()
        return len(self.data["favorites"]) < before

    # readings
    def add_reading(self, location, reading):
        entry = {"location": location,
                 "time": datetime.now().isoformat(timespec="seconds"),
                 **reading}
        self.data["readings"].append(entry)
        self.save()

    def get_readings(self, location=None, since=None):
        readings = list(self.data["readings"])
        if location is not None:
            readings = [r for r in readings if r["location"] == location]
        if since is not None:
            readings = [r for r in readings
                    if datetime.fromisoformat(r["time"]) >= since]
        return readings

    def location_names(self):
        names = {r["location"] for r in self.data["readings"]}
        names.update(f["name"] for f in self.data["favorites"])
        return sorted(names)

    # advisories
    def add_advisory(self, location, text):
        self.data["advisories"].append({
            "location": location,
            "time": datetime.now().isoformat(timespec="seconds"),
            "text": text})
        self.save()

    def list_advisories(self, location=None):
        if location is None:
            return list(self.data["advisories"])
        return [a for a in self.data["advisories"] if a["location"] == location]

    # export
    def export_csv(self, path, location=None):
        rows = self.get_readings(location)
        if not rows:
            return False
        fields = sorted({k for r in rows for k in r})
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
        except OSError as e:
            raise StorageError(f"Could not export CSV: {e}") from e
        return True