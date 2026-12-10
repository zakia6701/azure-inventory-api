"""Runtime configuration, read from the environment."""

import os
from pathlib import Path

# On App Service, /home is the only directory that survives a restart, so the
# DB_PATH app setting points there. Locally it falls back to the project folder.
DB_PATH = Path(os.getenv("DB_PATH", "inventory.db"))

API_TITLE = "Inventory API"
API_VERSION = "1.1.0"
