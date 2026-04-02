# bot/core/adb_controller.py — ADB device control: connect, screencap, tap
import subprocess
import time
import adbutils
from PIL import Image
from loguru import logger
from bot.config import (
    ADB_DEVICE_SERIAL, ADB_HOST, ADB_PORT,
    MAX_RECONNECT_ATTEMPTS, RECONNECT_BASE_DELAY,
)


class AdbController:
    def __init__(self):
        self.device = None
        self._connect()

    def _connect_wifi(self):
        """Connect to device via WiFi/localhost ADB (Termux mode)."""
        target = f"{ADB_HOST}:{ADB_PORT}"
        logger.info(f"WiFi ADB mode — connecting to {target}")
        result = subprocess.run(
            ["adb", "connect", target],
            capture_output=True, text=True, timeout=10,
        )
        if "connected" not in result.stdout.lower() and "already" not in result.stdout.lower():
            raise RuntimeError(f"adb connect failed: {result.stdout.strip()} {result.stderr.strip()}")
        client = adbutils.AdbClient()
        self.device = client.device(target)
        logger.info(f"Connected (WiFi): {self.device.serial}")

    def _connect_usb(self):
        """Connect via USB serial (original behavior)."""
        client = adbutils.AdbClient()
        if ADB_DEVICE_SERIAL:
            self.device = client.device(ADB_DEVICE_SERIAL)
        else:
            devices = client.device_list()
            if not devices:
                raise RuntimeError("No ADB devices found. Enable USB Debug.")
            self.device = devices[0]
        logger.info(f"Connected (USB): {self.device.serial}")

    def _connect(self):
        """Connect to device — WiFi mode if ADB_HOST set, else USB."""
        if ADB_HOST:
            self._connect_wifi()
        else:
            self._connect_usb()

    def reconnect(self) -> bool:
        """Exponential backoff reconnect. Returns True if successful."""
        for attempt in range(MAX_RECONNECT_ATTEMPTS):
            delay = RECONNECT_BASE_DELAY ** attempt
            logger.warning(f"Reconnect attempt {attempt + 1}/{MAX_RECONNECT_ATTEMPTS} in {delay}s")
            time.sleep(delay)
            try:
                self._connect()
                return True
            except Exception as e:
                logger.error(f"Reconnect failed: {e}")
        return False

    def screencap(self) -> Image.Image:
        """Capture screen, return PIL.Image (adbutils >= 2.8 uses screenshot())."""
        return self.device.screenshot()

    def tap(self, x: int, y: int) -> None:
        """Tap at (x, y) coordinates."""
        self.device.shell(f"input tap {x} {y}")
        logger.debug(f"Tap: ({x}, {y})")
