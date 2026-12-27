
import os
import sys
from pathlib import Path


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

APP_NAME = "CoreBank ATM"
APP_VERSION = "1.0.0"

APP_DESCRIPTION = "Real-World ATM Simulation System"


# ==========================================
# APPLICATION DATA DIRECTORY
# ==========================================

if getattr(sys, "frozen", False):

    APP_DATA_DIR = (
        Path(os.environ.get(
            "LOCALAPPDATA",
            Path.home() / "AppData" / "Local"
        ))
        / "CoreBankATM"
    )

else:

    APP_DATA_DIR = BASE_DIR


# ==========================================
# APPLICATION WINDOW
# ==========================================

WINDOW_TITLE = f"{APP_NAME} v{APP_VERSION}"

WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700

MIN_WINDOW_WIDTH = 900
MIN_WINDOW_HEIGHT = 600


# ==========================================
# THEME CONFIGURATION
# ==========================================

THEME = {

    "background": "#0B1120",

    "surface": "#111C30",

    "surface_light": "#1B2940",

    "primary": "#2563EB",

    "primary_hover": "#1D4ED8",

    "success": "#10B981",

    "danger": "#EF4444",

    "warning": "#F59E0B",

    "text": "#F8FAFC",

    "text_secondary": "#94A3B8",

    "border": "#26364F"

}


# ==========================================
# FONT CONFIGURATION
# ==========================================

FONT_FAMILY = "Segoe UI"

FONT_SIZE_SMALL = 10

FONT_SIZE_NORMAL = 12

FONT_SIZE_MEDIUM = 15

FONT_SIZE_LARGE = 22

FONT_SIZE_TITLE = 28


# ==========================================
# DIRECTORY CONFIGURATION
# ==========================================

DATABASE_DIR = APP_DATA_DIR / "database"

LOG_DIR = APP_DATA_DIR / "logs"

RECEIPT_DIR = APP_DATA_DIR / "receipts"

DATABASE_PATH = DATABASE_DIR / "atm_system.db"

LOG_FILE = LOG_DIR / "application.log"


# ==========================================
# DIRECTORY INITIALIZATION
# ==========================================

def create_project_directories():

    directories = [
        DATABASE_DIR,
        LOG_DIR,
        RECEIPT_DIR
    ]

    for directory in directories:

        directory.mkdir(
            parents=True,
            exist_ok=True
        )
