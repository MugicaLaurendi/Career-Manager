import os
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# Les sauvegardes sont hors du dossier de l'application : une mise à jour ne les écrase pas.
# CAREER_MANAGER_HOME permet de choisir un autre emplacement (tests, clé USB...).
USER_DIR = Path(
    os.environ.get("CAREER_MANAGER_HOME")
    or Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "CareerManager"
).resolve()
DATABASE_PATH = USER_DIR / "database.duckdb"
PROFILE_IMAGES_DIR = USER_DIR / "profiles"


def prepare_user_dir():
    """Crée le dossier de sauvegarde et y copie une seule fois l'ancienne sauvegarde de data/."""

    PROFILE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    legacy_database = DATA_DIR / "database.duckdb"
    if DATABASE_PATH.exists() or not legacy_database.exists():
        return

    for image in (DATA_DIR / "images" / "profiles").glob("*.png"):
        shutil.copy2(image, PROFILE_IMAGES_DIR / image.name)

    legacy_wal = DATA_DIR / "database.duckdb.wal"
    if legacy_wal.exists():
        shutil.copy2(legacy_wal, USER_DIR / "database.duckdb.wal")

    # La base n'apparaît sous son nom définitif qu'une fois entièrement copiée
    temporary = USER_DIR / "database.duckdb.tmp"
    shutil.copy2(legacy_database, temporary)
    os.replace(temporary, DATABASE_PATH)
