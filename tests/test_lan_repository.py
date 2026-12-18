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
    assert api.calls[3][0:2] == ("create", "fuel")


def test_repository_rejects_non_list_api_response():
    class BadApi(FakeApi):
        def list_records(self, resource, limit=200):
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
