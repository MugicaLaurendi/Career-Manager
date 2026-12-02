import os
import shutil
from pathlib import Path

from scripts.config import CONFIG


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# Saves live outside the application folder, so an update does not overwrite them.
# CAREER_MANAGER_HOME allows choosing another location (tests, USB stick...).
USER_DIR = Path(
    os.environ.get("CAREER_MANAGER_HOME")
    or Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / CONFIG["saves"]["folder_name"]
).resolve()
DATABASE_PATH = USER_DIR / CONFIG["saves"]["database_file"]
PROFILE_IMAGES_DIR = USER_DIR / "profiles"


def prepare_user_dir():
    """Create the save folder and copy the old save from data/ into it, once only."""

    PROFILE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    legacy_database = DATA_DIR / "database.duckdb"
    if DATABASE_PATH.exists() or not legacy_database.exists():
        return

    for image in (DATA_DIR / "images" / "profiles").glob("*.png"):
        shutil.copy2(image, PROFILE_IMAGES_DIR / image.name)

    legacy_wal = DATA_DIR / "database.duckdb.wal"
    if legacy_wal.exists():
        shutil.copy2(legacy_wal, USER_DIR / "database.duckdb.wal")

    # The database only gets its final name once fully copied
    temporary = USER_DIR / "database.duckdb.tmp"
    shutil.copy2(legacy_database, temporary)
    os.replace(temporary, DATABASE_PATH)
