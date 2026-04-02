# bot/main.py — Entry point: wires all modules, runs main bot loop
import sys
import time
import random
import signal
import threading
from datetime import datetime
from loguru import logger
from adbutils import AdbError

from bot.config import LOOP_DELAY_MIN, LOOP_DELAY_MAX, LOGS_DIR, SCREEN_WIDTH, SCREEN_HEIGHT
from bot.core.adb_controller import AdbController
from bot.core.screen_capture import ScreenCapture
from bot.core.template_matcher import TemplateMatcher
from bot.core.state_machine import StateMachine, BotState
from bot.game.actions import ActionDispatcher, ACTION_REGISTRY

# ── Logging setup ──────────────────────────────────────────────
LOGS_DIR.mkdir(exist_ok=True)
log_file = LOGS_DIR / f"bot-{datetime.now().strftime('%Y-%m-%d')}.log"
logger.remove()
# Plain text format, enqueue=True for thread-safe serial output
logger.add(sys.stderr, level="INFO", colorize=False, enqueue=True,
           format="{time:HH:mm:ss} | {level: <8} | {message}")
logger.add(log_file, level="DEBUG", rotation="1 day", retention="7 days", enqueue=True)

# ── Thread-safe control events ───────────────────────────────────
_stop_event = threading.Event()   # set → stop the main loop
_pause_event = threading.Event()  # set → bot is paused


def _is_running() -> bool:
    return not _stop_event.is_set()


def _is_paused() -> bool:
    return _pause_event.is_set()


def signal_handler(sig, frame):
    logger.info("Ctrl+C received — shutting down gracefully...")
    _stop_event.set()


signal.signal(signal.SIGINT, signal_handler)


# ── Non-blocking keyboard input (Unix/macOS) ────────────────────
def keyboard_listener(matcher: TemplateMatcher):
    """Listen for keypresses in a background thread (Unix/macOS only)."""
    try:
        import tty
        import termios
    except ImportError:
        logger.warning("tty/termios not available — keyboard controls disabled (Windows?)")
        return

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        while _is_running():
            ch = sys.stdin.read(1)
            if ch == 'q':
                logger.info("Quit requested")
                _stop_event.set()
            elif ch == 'p':
                if _is_paused():
                    _pause_event.clear()
                    logger.info("Resumed")
                else:
                    _pause_event.set()
                    logger.info("Paused")
            elif ch == 'r':
                matcher.reload()
                logger.info("Templates reloaded")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


# ── Main ────────────────────────────────────────────────────────
def main():
    logger.info("=== World of Airport Bot starting ===")
    logger.info("Controls: [p] pause/resume  [r] reload templates  [q] quit")

    # Init modules
    adb = AdbController()
    matcher = TemplateMatcher()
    state = StateMachine()
    dispatcher = ActionDispatcher(adb, matcher)

    # sequence_only templates không được dispatch trực tiếp → loại khỏi find_best
    _sequence_only = frozenset(n for n, a in ACTION_REGISTRY.items() if a.sequence_only)
    # priority_map: include cả negative priority (e.g. btn-need-action=-1 luôn thua panel buttons)
    _priority_map = {n: a.priority for n, a in ACTION_REGISTRY.items() if a.priority != 0}

    # Start keyboard listener thread
    kb_thread = threading.Thread(target=keyboard_listener, args=(matcher,), daemon=True)
    kb_thread.start()

    # Stats
    tap_count = 0
    loop_count = 0
    start_time = time.time()

    state.transition(BotState.SCANNING)

    while _is_running():
        loop_count += 1

        if _is_paused():
            time.sleep(0.5)
            continue

        try:
            # Capture & detect
            raw = adb.screencap()
            if raw is None:
                logger.warning("screencap returned None — skipping loop")
                time.sleep(1)
                continue
            screen = ScreenCapture.to_array(raw)
            match = matcher.find_best(screen, exclude=_sequence_only, priority_map=_priority_map)

            # Decide & act
            if match:
                state.on_match_found()
                if dispatcher.dispatch(match, screen):
                    tap_count += 1
                state.on_action_done()
            else:
                stuck = state.on_no_match()
                if stuck:
                    cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
                    logger.warning(f"Stuck detected — tapping center ({cx}, {cy}) to reset UI")
                    adb.tap(cx, cy)

            # Log stats every 50 loops
            if loop_count % 50 == 0:
                uptime = int(time.time() - start_time)
                fps = loop_count / max(uptime, 1)
                logger.info(f"Stats — taps: {tap_count} | uptime: {uptime}s | ~{fps:.1f} loops/s")

        except AdbError as e:
            logger.error(f"ADB error: {e}")
            state.on_error()
            if not adb.reconnect():
                logger.critical("Failed to reconnect after max attempts. Stopping.")
                break
            state.on_recover()

        except Exception as e:
            logger.exception(f"Unexpected error: {e}")
            time.sleep(1)

        # Random jitter delay
        time.sleep(random.uniform(LOOP_DELAY_MIN, LOOP_DELAY_MAX))

    uptime = int(time.time() - start_time)
    logger.info(f"=== Bot stopped — taps: {tap_count} | uptime: {uptime}s ===")


if __name__ == "__main__":
    main()
