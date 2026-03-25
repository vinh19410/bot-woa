# bot/config.py — Centralized configuration for World of Airport bot
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).parent.parent
TEMPLATES_DIR = ROOT_DIR / "templates"
LOGS_DIR = ROOT_DIR / "logs"

# ADB settings
ADB_DEVICE_SERIAL = None  # None = auto-detect first device
ADB_SCREENCAP_TIMEOUT = 10  # seconds

# Template matching
MATCH_THRESHOLD = 0.85       # Confidence threshold (0.0–1.0)

# State machine
NO_MATCH_WAIT_TICKS = 3      # Consecutive no-match loops before entering WAITING

# Bot loop timing (seconds)
LOOP_DELAY_MIN = 0.3         # Random jitter range min
LOOP_DELAY_MAX = 0.6         # Random jitter range max
TAP_DELAY = 0.1              # Delay after each tap

# Reconnect
MAX_RECONNECT_ATTEMPTS = 5
RECONNECT_BASE_DELAY = 2     # Exponential backoff base (seconds)
