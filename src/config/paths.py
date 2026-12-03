"""Filesystem locations for bundled resources and existing user data."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = PROJECT_ROOT / 'assets'
QML_DIR = PROJECT_ROOT / 'ui' / 'qml'
PALLET_TEMPLATES_DIR = PROJECT_ROOT / 'templates' / 'pallets'
LIBRARY_DIR = PROJECT_ROOT / 'pallets_lib'
LAYER_DEFAULTS_PATH = PROJECT_ROOT / 'default_layer_blocks.json'
CONFIG_DIR = Path(__file__).resolve().parent
