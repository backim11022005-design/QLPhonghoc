"""Application configuration."""

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = BASE_DIR / "app"
RESOURCE_DIR = APP_DIR / "resources"
UI_DIR = RESOURCE_DIR / "ui"
STYLE_DIR = RESOURCE_DIR / "styles"
DATABASE_DIR = APP_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "classroom_manager.sqlite"

APP_NAME = "Quan ly phong hoc"
APP_VERSION = "0.1.0"

