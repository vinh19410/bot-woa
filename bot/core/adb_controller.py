# bot/core/adb_controller.py — ADB device control: connect, screencap, tap
import time
import adbutils
from PIL import Image
from loguru import logger
from bot.config import (ADB_DEVICE_SERIAL, MAX_RECONNECT_ATTEMPTS, RECONNECT_BASE_DELAY)


class AdbController:
    def __init__(self):
        self.device = None
        self._connect()

    def _connect(self):
        """Connect to first available device or by serial."""
        client = adbutils.AdbClient()
        if ADB_DEVICE_SERIAL:
            self.device = client.device(ADB_DEVICE_SERIAL)
        else:
            devices = client.device_list()
            if not devices:
                raise RuntimeError("No ADB devices found. Enable USB Debug.")
            self.device = devices[0]
        logger.info(f"Connected: {self.device.serial}")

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
