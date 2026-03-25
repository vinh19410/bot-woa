# bot/core/state_machine.py — Bot state management and transition logic
from enum import Enum, auto
from loguru import logger
from bot.config import NO_MATCH_WAIT_TICKS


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

    def transition(self, new_state: BotState):
        logger.debug(f"State: {self.state.name} → {new_state.name}")
        self.state = new_state

    def on_match_found(self):
        self.transition(BotState.ACTING)

    def on_action_done(self):
        self.transition(BotState.SCANNING)

    def on_no_match(self):
        self._wait_ticks += 1
        if self._wait_ticks >= NO_MATCH_WAIT_TICKS:  # consecutive no-match → WAITING
            self._wait_ticks = 0
            self.transition(BotState.WAITING)

    def on_error(self):
        self.transition(BotState.ERROR)

    def on_recover(self):
        self._wait_ticks = 0
        self.transition(BotState.SCANNING)
