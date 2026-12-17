"""Small psycopg connection helper; all SQL values are parameterized."""
import psycopg
from psycopg.rows import dict_row
from .settings import get_settings


def connect():
    settings = get_settings()
    return psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5)
