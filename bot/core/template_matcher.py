# bot/core/template_matcher.py — OpenCV template matching for game signal detection
from dataclasses import dataclass
from typing import Optional
import cv2
import numpy as np
from loguru import logger
from bot.config import TEMPLATES_DIR, MATCH_THRESHOLD


@dataclass
class MatchResult:
    template_name: str
    x: int           # center x
    y: int           # center y
    confidence: float


class TemplateMatcher:
    def __init__(self):
        # Load all PNG templates from templates/ dir into memory
        self._templates: dict[str, np.ndarray] = {}
        self._load_templates()

    def _load_templates(self):
        """Load all .png templates from TEMPLATES_DIR. Skips if dir doesn't exist."""
        if not TEMPLATES_DIR.exists():
            logger.warning(f"Templates dir not found: {TEMPLATES_DIR} — running with 0 templates")
            return
        for path in TEMPLATES_DIR.glob("*.png"):
            tmpl = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if tmpl is not None:
                self._templates[path.stem] = tmpl
                logger.debug(f"Loaded template: {path.stem}")
        logger.info(f"Templates loaded: {len(self._templates)}")

    def reload(self):
        """Hot-reload templates (call after adding new PNGs)."""
        self._templates.clear()
        self._load_templates()

    def find_best(self, screen_bgr: np.ndarray,
                  exclude: frozenset[str] | None = None,
                  priority_map: dict[str, int] | None = None) -> Optional[MatchResult]:
        """Find the highest-priority + highest-confidence template match on screen.
        exclude: set of template names to skip (e.g. sequence_only templates).
        priority_map: dict[name → priority]; higher priority wins over confidence score.
        """
        screen_gray = cv2.cvtColor(screen_bgr, cv2.COLOR_BGR2GRAY)
        best: Optional[MatchResult] = None
        best_priority: int = -1

        for name, tmpl in self._templates.items():
            if exclude and name in exclude:
                continue
            res = cv2.matchTemplate(screen_gray, tmpl, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)

            if max_val >= MATCH_THRESHOLD:
                h, w = tmpl.shape
                cx = max_loc[0] + w // 2
                cy = max_loc[1] + h // 2
                match = MatchResult(name, cx, cy, max_val)
                prio = priority_map.get(name, 0) if priority_map else 0
                # Ưu tiên: priority cao hơn thắng; nếu bằng priority → so score
                if best is None or (prio, max_val) > (best_priority, best.confidence):
                    best = match
                    best_priority = prio

        if best:
            logger.debug(f"Match: {best.template_name} @ ({best.x},{best.y}) conf={best.confidence:.3f} prio={best_priority}")
        return best

    def find_one(self, screen_bgr: np.ndarray, name: str) -> Optional[MatchResult]:
        """Find a specific template by name on screen. Returns None if not found."""
        tmpl = self._templates.get(name)
        if tmpl is None:
            logger.warning(f"Template '{name}' not loaded")
            return None
        screen_gray = cv2.cvtColor(screen_bgr, cv2.COLOR_BGR2GRAY)
        res = cv2.matchTemplate(screen_gray, tmpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val < MATCH_THRESHOLD:
            return None
        h, w = tmpl.shape
        cx = max_loc[0] + w // 2
        cy = max_loc[1] + h // 2
        logger.debug(f"find_one '{name}' @ ({cx},{cy}) conf={max_val:.3f}")
        return MatchResult(name, cx, cy, max_val)
