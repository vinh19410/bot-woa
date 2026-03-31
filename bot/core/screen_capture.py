# bot/core/screen_capture.py — Convert PIL.Image from ADB to numpy array
import numpy as np
from PIL import Image


class ScreenCapture:
    @staticmethod
    def to_array(pil_image: Image.Image) -> np.ndarray:
        """Convert PIL.Image → BGR numpy array (OpenCV format)."""
        rgb = pil_image.convert("RGB")
        arr = np.array(rgb)
        return arr[:, :, ::-1]  # RGB → BGR

    @staticmethod
    def to_gray(pil_image: Image.Image) -> np.ndarray:
        """Convert PIL.Image → grayscale numpy array."""
        return np.array(pil_image.convert("L"))
