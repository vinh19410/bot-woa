# bot/game/actions.py — Game-specific action dispatcher
# Maps detected template names to tap actions
import time
from dataclasses import dataclass
from typing import Optional
from loguru import logger

from bot.core.adb_controller import AdbController
from bot.core.template_matcher import MatchResult
from bot.config import TAP_DELAY


@dataclass
class GameAction:
    """Defines what to do when a template is matched."""
    description: str
    # tap_at_match=True → tap at MatchResult coords; False → use fixed_x/fixed_y
    tap_at_match: bool = True
    fixed_x: Optional[int] = None
    fixed_y: Optional[int] = None


# Registry: template_name → GameAction
# Add new entries here as new game signals are identified
ACTION_REGISTRY: dict[str, GameAction] = {
    "btn-tap-plane": GameAction(
        description="Tap máy bay khi xuất hiện",
        tap_at_match=True,
    ),
    "btn-collect-reward": GameAction(
        description="Thu thập reward sau nhiệm vụ",
        tap_at_match=True,
    ),
    "btn-confirm": GameAction(
        description="Xác nhận popup",
        tap_at_match=True,
    ),
    "btn-skip": GameAction(
        description="Bỏ qua animation",
        tap_at_match=True,
    ),
    # Thêm actions mới tại đây khi có template mới
}


class ActionDispatcher:
    def __init__(self, adb: AdbController):
        self._adb = adb

    def dispatch(self, match: MatchResult) -> bool:
        """Execute action for matched template. Returns True if action taken."""
        action = ACTION_REGISTRY.get(match.template_name)
        if action is None:
            logger.warning(f"No action registered for template: {match.template_name}")
            return False

        if action.tap_at_match:
            x, y = match.x, match.y
        elif action.fixed_x is not None and action.fixed_y is not None:
            x, y = action.fixed_x, action.fixed_y
        else:
            logger.error(f"Action '{match.template_name}' has no valid tap coords")
            return False

        logger.info(f"Action: {action.description} → tap({x}, {y})")
        self._adb.tap(x, y)
        time.sleep(TAP_DELAY)
        return True
