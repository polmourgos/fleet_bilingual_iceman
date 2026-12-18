"""Per-workstation vehicle photo references for LAN mode.

Photo files are deliberately not uploaded to the central server. This small
index stores local paths keyed by normalized vehicle plate on each workstation.
"""
import json
import os
import unicodedata

from config import IMAGES_DIR


INDEX_PATH = os.path.join(IMAGES_DIR, "vehicle_photos.json")


def _key(plate):
    value = unicodedata.normalize("NFKC", str(plate or "").strip().upper())
    return value


def _read():
    try:
        with open(INDEX_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}


def get_vehicle_photo(plate):
    path = _read().get(_key(plate))
    return path if isinstance(path, str) and path else None


def set_vehicle_photo(plate, path):
    key = _key(plate)
    if not key:
        raise ValueError("Vehicle plate is required")
    data = _read()
    if path:
        data[key] = os.path.abspath(path)
    else:
        data.pop(key, None)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    temporary = INDEX_PATH + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.replace(temporary, INDEX_PATH)


def rename_vehicle_photo(old_plate, new_plate):
    data = _read()
    old_key, new_key = _key(old_plate), _key(new_plate)
    if old_key in data and old_key != new_key:
        data[new_key] = data.pop(old_key)
        os.makedirs(IMAGES_DIR, exist_ok=True)
        temporary = INDEX_PATH + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(temporary, INDEX_PATH)
