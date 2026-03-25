# bot/core/screen_capture.py — Convert ADB screencap bytes to numpy array
import io
import numpy as np
from PIL import Image


class ScreenCapture:
    @staticmethod
    def to_array(png_bytes: bytes) -> np.ndarray:
        """Convert raw PNG bytes → BGR numpy array (OpenCV format)."""
        img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        arr = np.array(img)
        return arr[:, :, ::-1]  # RGB → BGR

    @staticmethod
    def to_gray(png_bytes: bytes) -> np.ndarray:
        """Convert raw PNG bytes → grayscale numpy array."""
        img = Image.open(io.BytesIO(png_bytes)).convert("L")
        return np.array(img)
