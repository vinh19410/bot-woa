# bot/core/state_machine.py — Bot state management and transition logic
from enum import Enum, auto
from loguru import logger
from bot.config import NO_MATCH_WAIT_TICKS, STUCK_RESET_TICKS


class BotState(Enum):
    IDLE = auto()
    SCANNING = auto()
    ACTING = auto()
    WAITING = auto()
    ERROR = auto()


class StateMachine:
    def __init__(self):
        self.state = BotState.IDLE
        self._wait_ticks = 0
        self._stuck_ticks = 0  # consecutive no-match counter for UI reset detection

    def transition(self, new_state: BotState):
        logger.debug(f"State: {self.state.name} → {new_state.name}")
        self.state = new_state

    def on_match_found(self):
        self._stuck_ticks = 0  # reset stuck counter on any match
        self.transition(BotState.ACTING)

    def on_action_done(self):
        self.transition(BotState.SCANNING)

    def on_no_match(self) -> bool:
        """Xử lý trường hợp không tìm thấy template.
        Trả về True nếu đã đạt ngưỡng stuck → cần tap center để reset UI."""
        self._wait_ticks += 1
        self._stuck_ticks += 1
        if self._wait_ticks >= NO_MATCH_WAIT_TICKS:  # consecutive no-match → WAITING
            self._wait_ticks = 0
            self.transition(BotState.WAITING)
        if self._stuck_ticks >= STUCK_RESET_TICKS:
            self._stuck_ticks = 0
            return True  # caller should tap center to reset UI
        return False

    def on_error(self):
        self.transition(BotState.ERROR)

    def on_recover(self):
        self._wait_ticks = 0
        self._stuck_ticks = 0
        self.transition(BotState.SCANNING)
