"""
Pytest configuration fixture: ensures SQLite tables are created before running tests.
"""
import pytest
from backend.database import init_db


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Initializes tables for test session."""
    init_db()
