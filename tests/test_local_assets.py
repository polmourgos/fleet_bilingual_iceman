import json

from client.local_assets import (
    get_vehicle_photo,
    rename_vehicle_photo,
    set_vehicle_photo,
)


def test_vehicle_photo_index_is_local_and_plate_keyed(tmp_path, monkeypatch):
    import client.local_assets as assets
    monkeypatch.setattr(assets, "IMAGES_DIR", str(tmp_path))
    monkeypatch.setattr(assets, "INDEX_PATH", str(tmp_path / "vehicle_photos.json"))

    set_vehicle_photo("abc-123", "/local/images/truck.jpg")
    assert get_vehicle_photo("ABC-123") == "/local/images/truck.jpg"
    rename_vehicle_photo("ABC-123", "XYZ-999")
    assert get_vehicle_photo("ABC-123") is None
    assert get_vehicle_photo("xyz-999") == "/local/images/truck.jpg"

    saved = json.loads((tmp_path / "vehicle_photos.json").read_text(encoding="utf-8"))
    assert saved == {"XYZ-999": "/local/images/truck.jpg"}


def test_clearing_vehicle_photo_removes_only_local_reference(tmp_path, monkeypatch):
    import client.local_assets as assets
    monkeypatch.setattr(assets, "IMAGES_DIR", str(tmp_path))
    monkeypatch.setattr(assets, "INDEX_PATH", str(tmp_path / "vehicle_photos.json"))

    set_vehicle_photo("ABC-123", "/local/images/truck.jpg")
    set_vehicle_photo("ABC-123", None)
    assert get_vehicle_photo("ABC-123") is None
