from client.repository import LanFleetRepository


class FakeApi:
    def __init__(self):
        self.calls = []
        self.rows = {
            "vehicles": [{"id": 4, "plate": "ABC-123"}],
            "drivers": [{"id": 8, "name": "Νίκος", "surname": "Παπαδόπουλος"}],
            "movements": [],
            "fuel": [],
            "tank": [],
            "pump": [],
            "purposes": [
                {"id": 1, "name": "Αποκομιδή", "active": 1, "category": "operation"},
                {"id": 2, "name": "Παλαιός", "active": 0, "category": "operation"},
            ],
            "settings": [],
        }

    def list_records(self, resource, limit=200, offset=0):
        self.calls.append(("list", resource, limit, offset))
        return self.rows[resource][offset:offset + limit]

    def create_record(self, resource, values):
        self.calls.append(("create", resource, values))
        return {"id": 99, **values}

    def update_record(self, resource, record_id, values):
        self.calls.append(("update", resource, record_id, values))
        return {"id": record_id, **values}

    def create_fuel_transaction(self, values):
        self.calls.append(("fuel_transaction", values))
        return {"fuel": {"id": 99}, **values}


def test_repository_lists_shared_records_as_dicts():
    api = FakeApi()
    repo = LanFleetRepository(api)
    assert repo.vehicles() == [{"id": 4, "plate": "ABC-123"}]
    assert repo.drivers()[0]["id"] == 8
    assert repo.vehicle_id_by_plate("abc-123") == 4
    assert repo.driver_id_by_name("ΝΙΚΟΣ", "ΠΑΠΑΔΟΠΟΥΛΟΣ") == 8


def test_repository_filters_purposes_without_mutating_source():
    repo = LanFleetRepository(FakeApi())
    assert [row["name"] for row in repo.purposes()] == ["Αποκομιδή"]
    assert [row["name"] for row in repo.purposes(active_only=False)] == [
        "Αποκομιδή", "Παλαιός"
    ]
    assert [row["name"] for row in repo.purposes(category="operation")] == [
        "Αποκομιδή"
    ]


def test_repository_routes_mutations_to_api_not_local_sql():
    api = FakeApi()
    repo = LanFleetRepository(api)
    vehicle = repo.create_vehicle("ABC-123", brand="Ford")
    movement = repo.create_movement(4, 8, "2026-12-18", 12000)
    closed = repo.close_movement(movement["id"], 12100)
    fuel = repo.create_fuel_entry(4, 8, "2026-12-18", 25.5, 12000, 50)
    assert vehicle["id"] == 99
    assert closed["end_km"] == 12100
    assert fuel["liters"] == 25.5
    assert api.calls[0][0:2] == ("create", "vehicles")
    assert api.calls[1][0:2] == ("create", "movements")
    assert api.calls[2] == ("update", "movements", 99, {"end_km": 12100})
    assert api.calls[3][0] == "fuel_transaction"
    assert api.calls[3][1]["vehicle_id"] == 4


def test_repository_rejects_non_list_api_response():
    class BadApi(FakeApi):
        def list_records(self, resource, limit=200, offset=0):
            return {"unexpected": "object"}
    repo = LanFleetRepository(BadApi())
    import pytest
    with pytest.raises(TypeError):
        repo.vehicles()



def test_repository_reads_all_pages():
    class PagedApi(FakeApi):
        def __init__(self):
            super().__init__()
            self.rows["vehicles"] = [{"id": i, "plate": f"P-{i}"} for i in range(1001)]

    api = PagedApi()
    rows = LanFleetRepository(api).vehicles()
    assert len(rows) == 1001
    assert rows[0]["id"] == 0
    assert rows[-1]["id"] == 1000
    assert [call[3] for call in api.calls] == [0, 500, 1000]


def test_repository_adapts_vehicle_and_driver_rows_for_legacy_treeviews():
    api = FakeApi()
    api.rows["vehicles"] = [
        {"id": 9, "plate": "ΖΖΖ-999", "brand": None, "vtype": "Φορτηγό", "purpose": None},
        {"id": 4, "plate": "ABC-123", "brand": "Ford", "vtype": "Van", "purpose": "Μεταφορές"},
    ]
    api.rows["drivers"] = [
        {"id": 8, "name": "Νίκος", "surname": "Παπαδόπουλος", "notes": None},
        {"id": 7, "name": "Αλέξης", "surname": "Άλφα", "notes": "Μόνιμος"},
    ]
    repo = LanFleetRepository(api)

    assert repo.vehicle_tree_rows() == [
        ("ABC-123", "Ford", "Van", "Μεταφορές"),
        ("ΖΖΖ-999", "", "Φορτηγό", ""),
    ]
    assert repo.vehicle_tree_rows("abc") == [
        ("ABC-123", "Ford", "Van", "Μεταφορές")
    ]
    assert repo.driver_tree_rows() == [
        ("Αλέξης", "Άλφα", "Μόνιμος"),
        ("Νίκος", "Παπαδόπουλος", ""),
    ]
    assert repo.driver_tree_rows("ΠΑΠΑΔΟΠΟΥΛΟΣ") == [
        ("Νίκος", "Παπαδόπουλος", "")
    ]


def test_repository_fetches_vehicle_and_driver_details_for_selection():
    repo = LanFleetRepository(FakeApi())
    assert repo.vehicle_by_plate("abc-123")["id"] == 4
    assert repo.driver_by_name("ΝΙΚΟΣ", "ΠΑΠΑΔΟΠΟΥΛΟΣ")["id"] == 8
    assert repo.vehicle_by_plate("missing") is None


def test_repository_updates_vehicle_and_driver_by_server_id():
    api = FakeApi()
    repo = LanFleetRepository(api)

    vehicle = repo.update_vehicle(4, plate="NEW-123", brand="Iveco")
    driver = repo.update_driver(8, notes="Ενημερωμένες σημειώσεις")

    assert vehicle == {"id": 4, "plate": "NEW-123", "brand": "Iveco"}
    assert driver == {"id": 8, "notes": "Ενημερωμένες σημειώσεις"}
    assert api.calls == [
        ("update", "vehicles", 4, {"plate": "NEW-123", "brand": "Iveco"}),
        ("update", "drivers", 8, {"notes": "Ενημερωμένες σημειώσεις"}),
    ]


def test_repository_builds_dropdown_choices_with_server_ids():
    api = FakeApi()
    api.rows["vehicles"] = [
        {"id": 9, "plate": "ΖΖΖ-999"},
        {"id": 4, "plate": "ABC-123"},
    ]
    api.rows["drivers"] = [
        {"id": 8, "name": "Νίκος", "surname": "Παπαδόπουλος"},
        {"id": 7, "name": "Αλέξης", "surname": "Άλφα"},
    ]
    repo = LanFleetRepository(api)

    assert repo.vehicle_choices() == {"ABC-123": 4, "ΖΖΖ-999": 9}
    assert repo.driver_choices() == {
        "Αλέξης Άλφα": 7,
        "Νίκος Παπαδόπουλος": 8,
    }


def test_repository_checks_active_vehicle_movements_and_local_photo_path():
    api = FakeApi()
    api.rows["vehicles"] = [
        {"id": 4, "plate": "ABC-123", "photo_path": "images/abc.jpg"}
    ]
    api.rows["movements"] = [
        {"id": 1, "vehicle_id": 4, "end_km": None},
        {"id": 2, "vehicle_id": 9, "end_km": 100},
    ]
    repo = LanFleetRepository(api)

    assert repo.is_vehicle_active(4) is True
    assert repo.is_vehicle_active(9) is False
    assert repo.vehicle_photo_path("abc-123") == "images/abc.jpg"
    assert repo.vehicle_photo_path("missing") is None


def test_repository_adapts_movements_for_active_and_today_treeviews():
    api = FakeApi()
    api.rows["vehicles"] = [{"id": 4, "plate": "ABC-123"}]
    api.rows["drivers"] = [{"id": 8, "name": "Νίκος", "surname": "Παπαδόπουλος"}]
    api.rows["movements"] = [
        {"id": 10, "movement_number": 12, "vehicle_id": 4, "driver_id": 8,
         "date": "2026-12-18", "start_km": 100, "end_km": None,
         "route": "Άργος", "purpose": "Υπηρεσία"},
        {"id": 9, "movement_number": 11, "vehicle_id": 4, "driver_id": 8,
         "date": "2026-12-18", "start_km": 80, "end_km": 95,
         "route": "Καστοριά", "purpose": "Μεταφορά"},
    ]
    active, completed = LanFleetRepository(api).movement_rows("2026-12-18")
    assert active == [(10, 12, "2026-12-18", "Νίκος Παπαδόπουλος",
                      "ABC-123", 100, "Άργος", "Υπηρεσία")]
    assert completed == [(9, 11, "2026-12-18", "Νίκος Παπαδόπουλος",
                          "ABC-123", 80, 95, "Καστοριά", "Μεταφορά", 15)]


def test_repository_rejects_movement_with_missing_related_records():
    import pytest
    api = FakeApi()
    api.rows["movements"] = [{"id": 1, "vehicle_id": 404, "driver_id": 8,
        "date": "2026-12-18", "start_km": 10, "end_km": None}]
    with pytest.raises(ValueError, match="missing vehicle or driver"):
        LanFleetRepository(api).movement_rows("2026-12-18")



def test_repository_returns_latest_vehicle_kilometers():
    api = FakeApi()
    api.rows["movements"] = [
        {"id": 1, "vehicle_id": 4, "start_km": 100, "end_km": 130},
        {"id": 2, "vehicle_id": 4, "start_km": 135, "end_km": None},
        {"id": 3, "vehicle_id": 8, "start_km": 900, "end_km": 950},
    ]
    repo = LanFleetRepository(api)
    assert repo.latest_vehicle_km(4) == 135
    assert repo.latest_vehicle_km(99) is None


def test_repository_lists_and_creates_tank_entries():
    api = FakeApi()
    api.rows["tank"] = [
        {"id": 2, "date": "2026-12-18", "liters": 120, "type": "fill", "notes": "Παραλαβή"},
        {"id": 1, "date": "2026-12-17", "liters": 30, "type": "consume", "notes": "Κατανάλωση"},
    ]
    repo = LanFleetRepository(api)

    assert repo.tank_entries() == api.rows["tank"]
    created = repo.create_tank_entry("2026-12-18", 500, "fill", "Νέος ανεφοδιασμός")
    assert created["liters"] == 500
    assert api.calls[-1] == ("create", "tank", {
        "date": "2026-12-18", "liters": 500, "type": "fill",
        "notes": "Νέος ανεφοδιασμός",
    })

def test_repository_creates_atomic_fuel_transaction_and_reads_shared_pump_counter():
    class FuelApi(FakeApi):
        def create_fuel_transaction(self, values):
            self.calls.append(("fuel_transaction", values))
            return {"fuel": {"id": 50}, "tank_balance": 200, "pump_updated": True}
        def update_pump_reading(self, new_reading, notes=None):
            self.calls.append(("pump_reading", new_reading, notes))
            return {"current_reading": new_reading, "liters_dispensed": 10}
    api = FuelApi()
    api.rows["settings"] = [{"setting_name": "pump_current_reading", "setting_value": "1768782"}]
    repo = LanFleetRepository(api)
    assert repo.current_pump_reading() == 1768782
    result = repo.create_fuel_transaction(4, 8, "2026-12-18", 25, 12000, 50, 1768807)
    assert result["fuel"]["id"] == 50
    assert api.calls[-1] == ("fuel_transaction", {
        "vehicle_id": 4, "driver_id": 8, "date": "2026-12-18",
        "liters": 25, "mileage": 12000, "cost": 50,
        "allow_insufficient_tank": False, "pump_reading": 1768807,
    })
    assert repo.update_pump_reading(1768817, "Έλεγχος")["liters_dispensed"] == 10


def test_repository_requires_shared_pump_setting():
    import pytest
    with pytest.raises(ValueError, match="δεν έχει ρυθμιστεί"):
        LanFleetRepository(FakeApi()).current_pump_reading()

def test_repository_creates_and_updates_purposes_in_shared_api():
    api = FakeApi()
    repo = LanFleetRepository(api)
    created = repo.create_purpose("Συντήρηση", "Εργασίες", "maintenance")
    updated = repo.update_purpose(99, active=0)
    assert created["name"] == "Συντήρηση"
    assert updated["active"] == 0
    assert api.calls == [
        ("create", "purposes", {"name": "Συντήρηση", "description": "Εργασίες", "category": "maintenance"}),
        ("update", "purposes", 99, {"active": 0}),
    ]

def test_repository_calculates_shared_driver_analytics_and_summary():
    api = FakeApi()
    api.rows["drivers"] = [
        {"id": 8, "name": "Νίκος", "surname": "Παπαδόπουλος"},
        {"id": 9, "name": "Μαρία", "surname": "Ιωάννου"},
    ]
    api.rows["vehicles"] = [
        {"id": 4, "plate": "ABC-123"},
        {"id": 5, "plate": "XYZ-999"},
    ]
    api.rows["movements"] = [
        {"id": 1, "driver_id": 8, "vehicle_id": 4, "date": "2026-01-05", "start_km": 100, "end_km": 200, "purpose": "Υπηρεσία"},
        {"id": 2, "driver_id": 8, "vehicle_id": 5, "date": "2026-02-05", "start_km": 200, "end_km": 350, "purpose": None},
        {"id": 3, "driver_id": 8, "vehicle_id": 4, "date": "2026-02-06", "start_km": 350, "end_km": None, "purpose": "Εκκρεμεί"},
        {"id": 4, "driver_id": 9, "vehicle_id": 5, "date": "2026-02-07", "start_km": 10, "end_km": 30, "purpose": "Άλλο"},
    ]
    api.rows["fuel"] = [
        {"id": 1, "driver_id": 8, "vehicle_id": 4, "date": "2026-01-08", "liters": 20, "cost": 30},
        {"id": 2, "driver_id": 8, "vehicle_id": 5, "date": "2026-02-08", "liters": 25, "cost": 40},
        {"id": 3, "driver_id": 9, "vehicle_id": 5, "date": "2026-02-09", "liters": 10, "cost": 15},
    ]
    repo = LanFleetRepository(api)
    analytics = repo.driver_analytics(8)
    assert analytics["total_movements"] == 3
    assert analytics["total_kilometers"] == 250
    assert analytics["total_fuel_liters"] == 45
    assert analytics["total_fuel_cost"] == 70
    assert analytics["avg_consumption_km_per_liter"] == 5.56
    assert analytics["most_used_vehicles"] == [
        {"plate": "ABC-123", "usage_count": 1, "total_km": 100},
        {"plate": "XYZ-999", "usage_count": 1, "total_km": 150},
    ]
    assert analytics["monthly_breakdown"] == [
        {"month": "2026-02", "movements": 1, "kilometers": 150, "fuel_liters": 25},
        {"month": "2026-01", "movements": 1, "kilometers": 100, "fuel_liters": 20},
    ]
    assert analytics["purpose_breakdown"] == [
        {"purpose": "Υπηρεσία", "count": 1, "total_km": 100},
        {"purpose": "Άλλο", "count": 1, "total_km": 150},
    ]
    assert repo.driver_analytics(8, "2026-02-01", "2026-02-28")["total_kilometers"] == 150
    summary = repo.all_drivers_summary()
    assert [row["driver_id"] for row in summary] == [8, 9]
    assert repo.driver_analytics(999) is None

def test_repository_calculates_vehicle_statistics_from_shared_records():
    api = FakeApi()
    api.rows["vehicles"] = [{"id": 4, "plate": "ABC-123", "brand": "Ford", "vtype": "Van", "purpose": "Service"}]
    api.rows["movements"] = [
        {"id": 1, "vehicle_id": 4, "start_km": 100, "end_km": 150},
        {"id": 2, "vehicle_id": 4, "start_km": 160, "end_km": 210},
        {"id": 3, "vehicle_id": 4, "start_km": 220, "end_km": None},
        {"id": 4, "vehicle_id": 9, "start_km": 5, "end_km": 10},
    ]
    result = LanFleetRepository(api).vehicle_statistics("ABC-123")
    assert result["vehicle"]["brand"] == "Ford"
    assert result["total_movements"] == 2
    assert result["total_km"] == 100
    assert result["average_km"] == 50
    assert result["min_start_km"] == 100
    assert result["max_end_km"] == 210
    assert result["active_movements"] == 1
    assert LanFleetRepository(api).vehicle_statistics("MISSING") is None


def test_repository_returns_vehicle_fuel_history_with_driver_names():
    import pytest
    api = FakeApi()
    api.rows["vehicles"] = [{"id": 4, "plate": "ABC-123"}]
    api.rows["drivers"] = [{"id": 8, "name": "Νίκος", "surname": "Παπαδόπουλος"}]
    api.rows["fuel"] = [
        {"id": 2, "vehicle_id": 4, "driver_id": 8, "date": "2026-12-18", "liters": 20, "mileage": 1200, "cost": 30},
        {"id": 1, "vehicle_id": 4, "driver_id": 8, "date": "2026-12-17", "liters": 10, "mileage": 1100, "cost": 15},
    ]
    repo = LanFleetRepository(api)
    assert repo.vehicle_fuel_history("ABC-123") == [
        ("2026-12-18", "Νίκος Παπαδόπουλος", 20, 1200, 30),
        ("2026-12-17", "Νίκος Παπαδόπουλος", 10, 1100, 15),
    ]
    api.rows["fuel"][0]["driver_id"] = 999
    with pytest.raises(ValueError, match="missing driver"):
        repo.vehicle_fuel_history("ABC-123")


def test_repository_builds_monthly_vehicle_report_from_shared_data():
    api = FakeApi()
    api.rows["vehicles"] = [
        {"id": 4, "plate": "ABC-123", "brand": "Ford", "vtype": "Van"},
        {"id": 5, "plate": "XYZ-999", "brand": "Volvo", "vtype": "Truck"},
    ]
    api.rows["movements"] = [
        {"id": 1, "vehicle_id": 4, "date": "2026-12-01", "start_km": 100, "end_km": 180},
        {"id": 2, "vehicle_id": 4, "date": "2026-12-15", "start_km": 180, "end_km": 230},
        {"id": 3, "vehicle_id": 4, "date": "2026-11-30", "start_km": 230, "end_km": 260},
        {"id": 4, "vehicle_id": 5, "date": "2026-12-10", "start_km": 50, "end_km": None},
    ]
    api.rows["fuel"] = [
        {"id": 1, "vehicle_id": 4, "date": "2026-12-02", "liters": 20},
        {"id": 2, "vehicle_id": 4, "date": "2026-12-20", "liters": 10},
        {"id": 3, "vehicle_id": 4, "date": "2026-11-20", "liters": 5},
    ]
    rows = LanFleetRepository(api).monthly_vehicle_report(12, 2026)
    assert rows[0] == {
        "plate": "ABC-123", "brand": "Ford", "type": "Van",
        "total_movements": 2, "total_km": 130, "min_km": 100, "max_km": 230,
        "total_fuel": 30.0, "fuel_refills": 2, "avg_fuel_per_refill": 15.0,
        "efficiency_km_per_liter": 130 / 30,
    }
    assert rows[1]["plate"] == "XYZ-999"
    assert rows[1]["total_movements"] == 0
    assert rows[1]["total_fuel"] == 0


def test_all_drivers_summary_reads_each_shared_resource_only_once():
    api = FakeApi()
    api.rows["drivers"] = [
        {"id": 8, "name": "Νίκος"},
        {"id": 9, "name": "Μαρία"},
    ]
    api.rows["movements"] = [
        {"id": 1, "driver_id": 8, "date": "2026-02-01",
         "start_km": 100, "end_km": 200},
        {"id": 2, "driver_id": 9, "date": "2026-02-02",
         "start_km": 50, "end_km": None},
        {"id": 3, "driver_id": 8, "date": "2026-01-31",
         "start_km": 200, "end_km": 250},
    ]
    api.rows["fuel"] = [
        {"id": 1, "driver_id": 8, "date": "2026-02-03", "liters": 20, "cost": 30},
        {"id": 2, "driver_id": 9, "date": "2026-02-04", "liters": 5, "cost": 8},
        {"id": 3, "driver_id": 8, "date": "2026-01-30", "liters": 10, "cost": 12},
    ]

    summary = LanFleetRepository(api).all_drivers_summary(
        "2026-02-01", "2026-02-28"
    )

    assert summary == [
        {
            "driver_id": 8, "driver_name": "Νίκος",
            "total_movements": 1, "total_kilometers": 100,
            "total_fuel_liters": 20.0, "total_fuel_cost": 30.0,
            "avg_consumption": 5.0, "avg_cost_per_km": 0.3,
        },
        {
            "driver_id": 9, "driver_name": "Μαρία",
            "total_movements": 1, "total_kilometers": 0,
            "total_fuel_liters": 5.0, "total_fuel_cost": 8.0,
            "avg_consumption": 0, "avg_cost_per_km": 0,
        },
    ]
    assert [(call[1], call[3]) for call in api.calls] == [
        ("drivers", 0), ("movements", 0), ("fuel", 0)
    ]
