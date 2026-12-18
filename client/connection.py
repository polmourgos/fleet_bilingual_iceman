"""LAN connection profiles and authentication helpers.

Profiles contain only the server URL and selected mode. Passwords and JWTs are
never persisted; the API client keeps the access token in memory only.
"""
from dataclasses import dataclass
from urllib.parse import urlsplit

from client.api_client import FleetApiClient


@dataclass(frozen=True)
class ConnectionProfile:
    mode: str = "local"
    server_url: str = "http://127.0.0.1:8000"

    def validated(self):
        if self.mode not in {"local", "lan"}:
            raise ValueError("Connection mode must be 'local' or 'lan'")
        if self.mode == "local":
            return ConnectionProfile(mode="local")
        return ConnectionProfile(mode="lan", server_url=normalize_server_url(self.server_url))


def normalize_server_url(value):
    """Validate a plain HTTP(S) origin; reject credentials and URL path tricks."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Enter the Fleet server address")
    candidate = value.strip().rstrip("/")
    try:
        parts = urlsplit(candidate)
        # Accessing .port also validates malformed/out-of-range ports.
        _ = parts.port
    except ValueError as exc:
        raise ValueError("Invalid Fleet server address") from exc
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("Server address must start with http:// or https://")
    if parts.username or parts.password:
        raise ValueError("Do not include a username or password in the server address")
    if parts.path not in {"", "/"} or parts.query or parts.fragment:
        raise ValueError("Enter only the server address and optional port, without a path")
    return candidate


def profile_from_settings(settings):
    """Read the connection profile from the existing user settings dictionary."""
    settings = settings if isinstance(settings, dict) else {}
    mode = settings.get("connection_mode", "local")
    url = settings.get("fleet_server_url", "http://127.0.0.1:8000")
    return ConnectionProfile(mode=mode, server_url=url).validated()


def profile_to_settings(profile):
    """Return only non-secret settings suitable for user_settings.json."""
    profile = profile.validated()
    return {
        "connection_mode": profile.mode,
        "fleet_server_url": profile.server_url if profile.mode == "lan" else "",
    }


def authenticate_lan(profile, username, password, timeout=5.0):
    """Verify server availability and log in; never fall back to local SQLite."""
    profile = profile.validated()
    if profile.mode != "lan":
        raise ValueError("LAN authentication requires LAN connection mode")
    if not username or not password:
        raise ValueError("Username and password are required")
    api = FleetApiClient(profile.server_url, timeout=timeout)
    api.health()
    api.login(username, password)
    return api

 
def gui_mode_supported(profile):
    """Whether the existing Tkinter GUI can safely run with this profile.

    LAN is intentionally blocked until every shared-data screen has migrated
    away from direct SQLite access. This prevents an accidental local fallback.
    """
    return profile.validated().mode == "local"
