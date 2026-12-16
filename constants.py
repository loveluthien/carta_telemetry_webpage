"""
constants.py — Shared configuration loader and domain constants for CARTA telemetry.
"""

import configparser
from datetime import date

import numpy as np


def load_config(path: str = "config") -> configparser.ConfigParser:
    """Read and return the INI configuration file."""
    cfg = configparser.ConfigParser()
    cfg.read(path)
    return cfg


INIT_DATE: date = date(2021, 12, 1)

COUNTRY_OPTIONS: list[tuple[str, str]] = [
    ("Australia", "AU"),
    ("Canada", "CA"),
    ("South Africa", "ZA"),
    ("Taiwan", "TW"),
    ("United States", "US"),
    ("All", ""),
]

TRACKED_COUNTRIES: list[str] = [code for _, code in COUNTRY_OPTIONS if code]

PERIOD_MAP: dict[str, str] = {
    "monthly": "MS",
    "weekly": "W",
    "daily": "d",
}

SIZE_RANGES: list[int] = [
    0,
    1,
    10,
    100,
    1024,
    10240,
    102400,
    1024**2,
    1024**2 * 10,
]

SIZE_LABELS: list[str] = [
    "<1MB",
    "1MB-10MB",
    "10MB-100MB",
    "100MB-1GB",
    "1GB-10GB",
    "10GB-100GB",
    "100GB-1TB",
    "1TB-10TB",
]

SIZE_LABEL_INDEX: dict[str, int] = {label: i for i, label in enumerate(SIZE_LABELS)}

SHAPE_BIN_START: float = 0.0
SHAPE_BIN_END: float = 5.0
SHAPE_BIN_SIZE: float = 0.2
SHAPE_NUM_BINS: int = 25
SHAPE_BIN_CENTERS: np.ndarray = np.round(
    np.arange(SHAPE_BIN_START + SHAPE_BIN_SIZE / 2, SHAPE_BIN_END, SHAPE_BIN_SIZE), 2
)

PLOT_ACTION_NAMES: list[str] = [
    "spectralProfileGeneration",
    "momentGeneration",
    "catalogLoading",
    "pvGeneration",
]

USERS_CHART_SPECS: dict[str, dict[str, str | None]] = {
    "unique_ip": {
        "title": "Unique IP counts",
        "bar_name": "unique IP",
        "y_title": "# Unique IP",
        "secondary_y_title": "# Cumulative Unique IP",
    },
    "uuid": {
        "title": "UUID counts",
        "bar_name": "uuid",
        "y_title": "# UUID",
        "secondary_y_title": "# Cumulative UUID",
    },
    "active_ip": {
        "title": "Active IP counts",
        "bar_name": "Active IP",
        "y_title": "# Active IP",
        "secondary_y_title": None,
    },
    "session": {
        "title": "Session counts",
        "bar_name": "session",
        "y_title": "# Session",
        "secondary_y_title": None,
    },
}
