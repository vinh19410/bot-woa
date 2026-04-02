# bot/config.py — Centralized configuration for World of Airport bot
import os
from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).parent.parent
TEMPLATES_DIR = ROOT_DIR / "templates"
LOGS_DIR = ROOT_DIR / "logs"

# ADB settings
ADB_DEVICE_SERIAL = None  # None = auto-detect first device
ADB_SCREENCAP_TIMEOUT = 10  # seconds
# WiFi / Termux local ADB mode (set via env vars)
ADB_HOST = os.getenv("ADB_HOST")          # e.g. "127.0.0.1"; None = USB mode
ADB_PORT = int(os.getenv("ADB_PORT", "5555"))

# Template matching
MATCH_THRESHOLD = 0.85       # Confidence threshold (0.0–1.0)

# Screen resolution — game chạy landscape, adbutils screenshot trả về PIL (1600, 720)
# ADB tap coordinate space: x 0..1599 (horizontal), y 0..719 (vertical)
SCREEN_WIDTH = 1600
SCREEN_HEIGHT = 720

# Danh sách toạ độ tap để reset UI khi bị stuck, thử theo thứ tự:
# trung tâm → vùng trên → vùng trái → vùng phải
RESET_TAP_POINTS: tuple[tuple[int, int], ...] = (
    (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),          # giữa màn hình
    # (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 5),          # vùng trên
    # (SCREEN_WIDTH // 5, SCREEN_HEIGHT // 2),          # vùng trái
    # (SCREEN_WIDTH * 4 // 5, SCREEN_HEIGHT // 2),      # vùng phải
)

# State machine
NO_MATCH_WAIT_TICKS = 3      # Consecutive no-match loops before entering WAITING
STUCK_RESET_TICKS = 10       # Consecutive no-match loops before tap-center UI reset

# Bot loop timing (seconds)
LOOP_DELAY_MIN = 0.3         # Random jitter range min
LOOP_DELAY_MAX = 0.6         # Random jitter range max
TAP_DELAY = 0.1              # Delay after each tap

# Reconnect
MAX_RECONNECT_ATTEMPTS = 5
RECONNECT_BASE_DELAY = 2     # Exponential backoff base (seconds)
