"""Test fixtures.

The important thing here: DB_PATH is set to a throwaway file *before* the app
package is imported, so running the suite never touches the real inventory.db.
app.config reads the environment at import time, so order matters.
"""

import os
import tempfile
from pathlib import Path

_TMP_DIR = Path(tempfile.mkdtemp(prefix="inventory-api-tests-"))
os.environ["DB_PATH"] = str(_TMP_DIR / "test.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import DB_PATH  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    """A client against an empty database. Each test starts from nothing."""
    DB_PATH.unlink(missing_ok=True)
    with TestClient(app) as test_client:
        yield test_client
    DB_PATH.unlink(missing_ok=True)


@pytest.fixture
def product():
    """A valid product payload."""
    return {
        "name": "Dell WD19S Dock",
        "sku": "DOCK-WD19S",
        "price": 199.99,
        "quantity": 12,
    }
