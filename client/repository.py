"""Explicit LAN repository boundary for shared fleet records.

This module deliberately exposes domain operations instead of pretending that
PostgreSQL is a SQLite cursor. The Tkinter UI can migrate screen-by-screen to
this interface while keeping PDF, printer, photo and export files local.
"""
import unicodedata

from client.api_client import FleetApiClient


def _normalize_lookup(value):
    """Normalize text consistently for case- and accent-insensitive lookups."""
    text = unicodedata.normalize("NFKD", str(value or "").casefold())
    return "".join(char for char in text if not unicodedata.combining(char)).strip()


class LanFleetRepository:
    """Repository for shared records stored by the central Fleet API."""

    def __init__(self, api: FleetApiClient):
        self.api = api

    def _all_records(self, resource, page_size=500):
        """Read every page so desktop lists/reports never silently truncate."""
        rows = []
        offset = 0
        while True:
            page = self.api.list_records(resource, limit=page_size, offset=offset)
            if not isinstance(page, list):
                raise TypeError("Fleet API list response must be a list")
            rows.extend(dict(row) for row in page)
            if len(page) < page_size:
                return rows
            offset += page_size

    def vehicles(self):
        return self._all_records("vehicles")

    def drivers(self):
        return self._all_records("drivers")

    def vehicle_tree_rows(self, search_term=""):
        """Return the legacy vehicle Treeview columns without exposing SQL rows."""
        needle = _normalize_lookup(search_term)
        rows = self.vehicles()
        rows.sort(key=lambda row: _normalize_lookup(row.get("plate", "")))
        if needle:
            rows = [row for row in rows
                    if needle in _normalize_lookup(row.get("plate", ""))]
        return [
            (row.get("plate", ""), row.get("brand") or "",
             row.get("vtype") or "", row.get("purpose") or "")
            for row in rows
        ]

    def driver_tree_rows(self, search_term=""):
        """Return the legacy driver Treeview columns in stable display order."""
        needle = _normalize_lookup(search_term)
        rows = self.drivers()
        rows.sort(key=lambda row: (
            _normalize_lookup(row.get("name", "")),
            _normalize_lookup(row.get("surname", "")),
        ))
        if needle:
            rows = [row for row in rows if needle in _normalize_lookup(
                f"{row.get('name', '')} {row.get('surname', '')}"
            )]
        return [
            (row.get("name", ""), row.get("surname", ""), row.get("notes") or "")
            for row in rows
        ]

    def vehicle_by_plate(self, plate):
        target = _normalize_lookup(plate)
        for row in self.vehicles():
            if _normalize_lookup(row.get("plate", "")) == target:
                return row
        return None

    def driver_by_name(self, name, surname):
        target = (_normalize_lookup(name), _normalize_lookup(surname))
        for row in self.drivers():
            if (_normalize_lookup(row.get("name", "")),
                _normalize_lookup(row.get("surname", ""))) == target:
                return row
        return None

    def vehicle_choices(self):
        """Return display labels mapped to stable server-side vehicle IDs."""
        rows = self.vehicles()
        rows.sort(key=lambda row: _normalize_lookup(row.get("plate", "")))
        return {
            row.get("plate", ""): row["id"]
            for row in rows if row.get("id") is not None and row.get("plate")
        }

    def driver_choices(self):
        """Return display labels mapped to stable server-side driver IDs."""
        rows = self.drivers()
        rows.sort(key=lambda row: (
            _normalize_lookup(row.get("name", "")),
            _normalize_lookup(row.get("surname", "")),
        ))
        return {
            f'{row.get("name", "")} {row.get("surname", "")}'.strip(): row["id"]
            for row in rows if row.get("id") is not None
        }

    def is_vehicle_active(self, vehicle_id):
        """Check active movements using shared API records, not local SQL."""
        return any(
            row.get("vehicle_id") == vehicle_id and row.get("end_km") is None
            for row in self.movements()
        )

    def vehicle_photo_path(self, plate):
        row = self.vehicle_by_plate(plate)
        return row.get("photo_path") if row else None

    def vehicle_id_by_plate(self, plate):
        target = _normalize_lookup(plate)
        for row in self.vehicles():
            if _normalize_lookup(row.get("plate", "")) == target:
                return row["id"]
        return None

    def driver_id_by_name(self, name, surname):
        target = (_normalize_lookup(name), _normalize_lookup(surname))
        for row in self.drivers():
            candidate = (
                _normalize_lookup(row.get("name", "")),
                _normalize_lookup(row.get("surname", "")),
            )
            if candidate == target:
                return row["id"]
        return None

    def movements(self):
        return self._all_records("movements")

    def fuel_entries(self):
        return self._all_records("fuel")

    def tank_entries(self):
        return self._all_records("tank")

    def pump_entries(self):
        return self._all_records("pump")

    def purposes(self, active_only=True, category=None):
        rows = self._all_records("purposes")
        if active_only:
            rows = [row for row in rows if row.get("active", 1)]
        if category is not None:
            rows = [row for row in rows if row.get("category") == category]
        return rows

    def settings(self):
        return self._all_records("settings")

    def vehicle_id_by_plate(self, plate):
        target = _normalize_lookup(plate)
        for row in self.vehicles():
            if _normalize_lookup(row.get("plate", "")) == target:
                return row["id"]
        return None

    def driver_id_by_name(self, name, surname):
        target = (_normalize_lookup(name), _normalize_lookup(surname))
        for row in self.drivers():
            candidate = (
                _normalize_lookup(row.get("name", "")),
                _normalize_lookup(row.get("surname", "")),
            )
            if candidate == target:
                return row["id"]
        return None

    @staticmethod
    def _within_date_range(value, start_date=None, end_date=None):
        value = str(value or "")[:10]
        if start_date and value < start_date: return False
        if end_date and value > end_date: return False
        return True

    def driver_analytics(self, driver_id, start_date=None, end_date=None):
        """Calculate driver analytics from complete shared records using legacy definitions."""
        driver = next((row for row in self.drivers() if row.get("id") == driver_id), None)
        if driver is None: return None
        movements = [row for row in self.movements() if row.get("driver_id") == driver_id
                     and self._within_date_range(row.get("date"), start_date, end_date)]
        all_fuels = self.fuel_entries()
        fuels = [row for row in all_fuels if row.get("driver_id") == driver_id
                 and self._within_date_range(row.get("date"), start_date, end_date)]
        completed = [row for row in movements if row.get("end_km") is not None]
        total_km = sum((row.get("end_km") or 0) - (row.get("start_km") or 0) for row in completed)
        total_liters = sum(float(row.get("liters") or 0) for row in fuels)
        total_cost = sum(float(row.get("cost") or 0) for row in fuels)
        analytics = {
            "driver_name": driver.get("name", ""), "driver_id": driver_id,
            "total_movements": len(movements), "total_kilometers": total_km,
            "total_fuel_liters": total_liters, "total_fuel_cost": total_cost,
            "avg_consumption_km_per_liter": round(total_km / total_liters, 2) if total_liters > 0 else 0,
            "avg_cost_per_km": round(total_cost / total_km, 3) if total_km > 0 else 0,
        }
        vehicles = {row.get("id"): row for row in self.vehicles()}
        usage = {}
        for row in completed:
            vehicle = vehicles.get(row.get("vehicle_id"))
            if vehicle is None: raise ValueError(f"Movement {row.get('id')} has a missing vehicle")
            item = usage.setdefault(vehicle.get("id"), {"plate": vehicle.get("plate", ""), "usage_count": 0, "total_km": 0})
            item["usage_count"] += 1
            item["total_km"] += (row.get("end_km") or 0) - (row.get("start_km") or 0)
        analytics["most_used_vehicles"] = sorted(usage.values(), key=lambda item: item["usage_count"], reverse=True)[:5]
        movement_months = {str(row.get("date") or "")[:7] for row in completed}
        monthly = []
        for month in sorted(movement_months, reverse=True)[:12]:
            month_movements = [row for row in completed if str(row.get("date") or "").startswith(month)]
            month_fuel = sum(float(row.get("liters") or 0) for row in all_fuels
                             if row.get("driver_id") == driver_id and str(row.get("date") or "").startswith(month))
            monthly.append({"month": month, "movements": len(month_movements),
                "kilometers": sum((row.get("end_km") or 0) - (row.get("start_km") or 0) for row in month_movements),
                "fuel_liters": month_fuel})
        analytics["monthly_breakdown"] = monthly
        purpose_groups = {}
        for row in completed:
            purpose = row.get("purpose") or "Άλλο"
            item = purpose_groups.setdefault(purpose, {"purpose": purpose, "count": 0, "total_km": 0})
            item["count"] += 1
            item["total_km"] += (row.get("end_km") or 0) - (row.get("start_km") or 0)
        analytics["purpose_breakdown"] = sorted(purpose_groups.values(), key=lambda item: item["count"], reverse=True)
        analytics["efficiency_per_100km"] = round(total_liters / total_km * 100, 2) if total_km > 0 else 0
        return analytics

    def all_drivers_summary(self, start_date=None, end_date=None):
        """Build the drivers overview from one shared-data read per resource."""
        drivers = self.drivers()
        movements = self.movements()
        fuels = self.fuel_entries()
        summary = []

        for driver in drivers:
            driver_id = driver.get("id")
            driver_movements = [
                row for row in movements
                if row.get("driver_id") == driver_id
                and self._within_date_range(row.get("date"), start_date, end_date)
            ]
            completed = [
                row for row in driver_movements if row.get("end_km") is not None
            ]
            total_km = sum(
                (row.get("end_km") or 0) - (row.get("start_km") or 0)
                for row in completed
            )
            driver_fuel = [
                row for row in fuels
                if row.get("driver_id") == driver_id
                and self._within_date_range(row.get("date"), start_date, end_date)
            ]
            total_liters = sum(float(row.get("liters") or 0) for row in driver_fuel)
            total_cost = sum(float(row.get("cost") or 0) for row in driver_fuel)
            summary.append({
                "driver_id": driver_id,
                "driver_name": driver.get("name", ""),
                "total_movements": len(driver_movements),
                "total_kilometers": total_km,
                "total_fuel_liters": total_liters,
                "total_fuel_cost": total_cost,
                "avg_consumption": round(total_km / total_liters, 2) if total_liters > 0 else 0,
                "avg_cost_per_km": round(total_cost / total_km, 3) if total_km > 0 else 0,
            })

        return sorted(summary, key=lambda item: item["total_kilometers"], reverse=True)
    def monthly_vehicle_report(self, month, year):
        """Aggregate monthly movement and fuel metrics for every shared vehicle."""
        month_prefix = f"{int(year):04d}-{int(month):02d}"
        movements = self.movements()
        fuels = self.fuel_entries()
        result = []
        for vehicle in sorted(self.vehicles(), key=lambda row: str(row.get("plate") or "")):
            vehicle_id = vehicle.get("id")
            completed = [row for row in movements
                if row.get("vehicle_id") == vehicle_id
                and str(row.get("date") or "").startswith(month_prefix)
                and row.get("end_km") is not None]
            starts = [row.get("start_km") for row in completed if row.get("start_km") is not None]
            ends = [row.get("end_km") for row in completed if row.get("end_km") is not None]
            total_km = sum((row.get("end_km") or 0) - (row.get("start_km") or 0) for row in completed)
            fuel_rows = [row for row in fuels if row.get("vehicle_id") == vehicle_id
                         and str(row.get("date") or "").startswith(month_prefix)]
            liters = [float(row.get("liters") or 0) for row in fuel_rows]
            total_fuel = sum(liters)
            result.append({
                "plate": vehicle.get("plate", ""), "brand": vehicle.get("brand"),
                "type": vehicle.get("vtype"), "total_movements": len(completed),
                "total_km": total_km, "min_km": min(starts) if starts else 0,
                "max_km": max(ends) if ends else 0, "total_fuel": total_fuel,
                "fuel_refills": len(liters),
                "avg_fuel_per_refill": total_fuel / len(liters) if liters else 0,
                "efficiency_km_per_liter": total_km / total_fuel if total_fuel and total_km else 0,
            })
        return result

    def vehicle_statistics(self, plate):
        """Return vehicle profile and movement statistics from shared records."""
        vehicle = self.vehicle_by_plate(plate)
        if vehicle is None:
            return None
        rows = [row for row in self.movements() if row.get("vehicle_id") == vehicle.get("id")]
        completed = [row for row in rows if row.get("end_km") is not None]
        distances = [(row.get("end_km") or 0) - (row.get("start_km") or 0) for row in completed]
        starts = [row.get("start_km") for row in completed if row.get("start_km") is not None]
        ends = [row.get("end_km") for row in completed if row.get("end_km") is not None]
        count, total_km = len(completed), sum(distances)
        return {"vehicle": vehicle, "total_movements": count, "total_km": total_km,
                "average_km": total_km / count if count else 0,
                "min_start_km": min(starts) if starts else 0,
                "max_end_km": max(ends) if ends else 0,
                "active_movements": sum(1 for row in rows if row.get("end_km") is None)}

    def vehicle_fuel_history(self, plate):
        """Return fuel rows joined to driver display names for a vehicle."""
        vehicle = self.vehicle_by_plate(plate)
        if vehicle is None:
            return None
        drivers = {row.get("id"): row for row in self.drivers()}
        rows = [row for row in self.fuel_entries() if row.get("vehicle_id") == vehicle.get("id")]
        rows.sort(key=lambda row: (str(row.get("date") or ""), row.get("id") or 0), reverse=True)
        result = []
        for row in rows:
            driver = drivers.get(row.get("driver_id"))
            if driver is None:
                raise ValueError(f"Fuel record {row.get('id')} has a missing driver")
            result.append((row.get("date", ""),
                f"{driver.get('name', '')} {driver.get('surname', '')}".strip(),
                row.get("liters") or 0, row.get("mileage"), row.get("cost") or 0))
        return result

    def create_vehicle(self, plate, brand=None, vtype=None, purpose=None, photo_path=None):
        return self.api.create_record("vehicles", {
            "plate": plate, "brand": brand, "vtype": vtype,
            "purpose": purpose, "photo_path": photo_path,
        })

    def update_vehicle(self, record_id, **values):
        return self.api.update_record("vehicles", record_id, values)

    def create_driver(self, name, surname, notes=None):
        return self.api.create_record("drivers", {
            "name": name, "surname": surname, "notes": notes,
        })

    def update_driver(self, record_id, **values):
        return self.api.update_record("drivers", record_id, values)

    def movements(self):
        return self._all_records("movements")

    def latest_vehicle_km(self, vehicle_id):
        rows = [row for row in self.movements() if row.get("vehicle_id") == vehicle_id]
        values = [value for row in rows for value in (row.get("end_km"), row.get("start_km")) if value is not None]
        return max(values) if values else None
    def movement_rows(self, today):
        """Adapt shared records to the active and completed movement Treeviews."""
        vehicles = {row["id"]: row for row in self.vehicles()}
        drivers = {row["id"]: row for row in self.drivers()}
        active, completed = [], []
        for row in self.movements():
            vehicle = vehicles.get(row.get("vehicle_id"))
            driver = drivers.get(row.get("driver_id"))
            if vehicle is None or driver is None:
                raise ValueError(f"Movement {row.get('id')} has a missing vehicle or driver")
            number = row.get("movement_number") or 0
            driver_name = f"{driver.get('name', '')} {driver.get('surname', '')}".strip()
            if row.get("end_km") is None:
                active.append((row["id"], number, row.get("date", ""), driver_name,
                    vehicle.get("plate", ""), row.get("start_km", 0),
                    row.get("route") or "", row.get("purpose") or ""))
            elif row.get("date") == today:
                completed.append((row["id"], number, row.get("date", ""), driver_name,
                    vehicle.get("plate", ""), row.get("start_km", 0), row.get("end_km"),
                    row.get("route") or "", row.get("purpose") or "",
                    (row.get("end_km") or 0) - (row.get("start_km") or 0)))
        active.sort(key=lambda item: (str(item[2]), item[0]), reverse=True)
        completed.sort(key=lambda item: item[0], reverse=True)
        return active, completed

    def create_movement(self, vehicle_id, driver_id, date, start_km, route=None, purpose=None):
        return self.api.create_record("movements", {
            "vehicle_id": vehicle_id, "driver_id": driver_id, "date": date,
            "start_km": start_km, "route": route, "purpose": purpose,
        })

    def close_movement(self, record_id, end_km):
        return self.api.update_record("movements", record_id, {"end_km": end_km})

    def create_fuel_entry(self, vehicle_id, driver_id, date, liters, mileage=None, cost=0):
        # Even callers using the simple helper must preserve tank accounting.
        return self.create_fuel_transaction(
            vehicle_id, driver_id, date, liters, mileage=mileage, cost=cost
        )

    def create_tank_entry(self, date, liters, entry_type, notes=None):
        return self.api.create_record("tank", {
            "date": date, "liters": liters, "type": entry_type, "notes": notes,
        })

    def create_pump_entry(self, date, reading, liters_dispensed,
                          vehicle_plate=None, driver_name=None, notes=None):
        return self.api.create_record("pump", {
            "date": date, "reading": reading, "liters_dispensed": liters_dispensed,
            "vehicle_plate": vehicle_plate, "driver_name": driver_name, "notes": notes,
        })

    def create_purpose(self, name, description=None, category="general"):
        return self.api.create_record("purposes", {
            "name": name, "description": description, "category": category,
        })

    def update_purpose(self, record_id, **values):
        return self.api.update_record("purposes", record_id, values)

    def update_setting(self, record_id, setting_value, notes=None):
        values = {"setting_value": setting_value}
        if notes is not None:
            values["notes"] = notes
        return self.api.update_record("settings", record_id, values)


    def create_fuel_transaction(self, vehicle_id, driver_id, date, liters, mileage=None, cost=0,
                                pump_reading=None, allow_insufficient_tank=False):
        values = {
            "vehicle_id": vehicle_id, "driver_id": driver_id, "date": date,
            "liters": liters, "mileage": mileage, "cost": cost,
            "allow_insufficient_tank": allow_insufficient_tank,
        }
        if pump_reading is not None:
            values["pump_reading"] = pump_reading
        return self.api.create_fuel_transaction(values)

    def current_pump_reading(self):
        for row in self.settings():
            if row.get("setting_name") == "pump_current_reading":
                return float(row.get("setting_value") or 0)
        raise ValueError("Η κεντρική μέτρηση αντλίας δεν έχει ρυθμιστεί στον server")

    def update_pump_reading(self, new_reading, notes=None):
        return self.api.update_pump_reading(new_reading, notes)