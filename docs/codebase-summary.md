# World of Airport Game Bot — Codebase Summary

## Overview
Python automation bot for the *World of Airport* mobile game. Runs on a real Android device via USB ADB, detecting in-game signals using OpenCV template matching and executing tap actions based on configurable game action rules.

**Tech Stack:** Python 3.11+, OpenCV, adbutils, loguru, NumPy

---

## Architecture

### Core Modules

#### `bot/config.py` — Configuration
Centralized settings: device serial, template directory, thresholds, timing params, reconnection policy.

**Key Settings:**
- `MATCH_THRESHOLD = 0.85` — Template confidence minimum
- `LOOP_DELAY_MIN/MAX = 0.3–0.6` — Random loop delay (jitter)
- `MAX_RECONNECT_ATTEMPTS = 5` — Exponential backoff on ADB loss

#### `bot/core/adb_controller.py` — ADB Device Control
Wraps adbutils client: connects to device (USB or WiFi), captures screenshots, executes tap commands.

**Connection Modes:**
- **USB:** Direct adbutils connection (default)
- **WiFi:** Set `ADB_HOST` env var (localhost/IP) + `ADB_PORT` (default 5555) to connect over network (e.g., Termux on Android)

**Methods:**
- `_connect()` — Auto-detect USB or connect via `ADB_HOST:ADB_PORT`
- `_connect_usb()` — Direct USB ADB connection
- `_connect_wifi()` — Network ADB connection
- `reconnect()` — Exponential backoff (2^attempt seconds)
- `screencap()` → PNG bytes
- `tap(x, y)` — Execute input tap

#### `bot/core/screen_capture.py` — Screen Processing
Converts PNG bytes → OpenCV-compatible BGR NumPy array.

**Key Method:**
- `ScreenCapture.to_array(png_bytes)` → np.ndarray (height, width, 3)

#### `bot/core/template_matcher.py` — Template Matching
Loads PNG templates from `bot/templates/` directory, performs OpenCV TM_CCOEFF_NORMED matching against screen capture.

**Key Methods:**
- `_load_templates()` — Scan `templates/` for *.png files (grayscale)
- `find_best(screen)` → `MatchResult` (template_name, x, y, confidence) or None
- `reload()` — Hot-reload templates without restart

#### `bot/core/state_machine.py` — State Management
5-state FSM: IDLE, SCANNING, ACTING, WAITING, ERROR.

**Transitions:**
- Match found → ACTING → SCANNING
- No match (3 consecutive) → WAITING
- Error → ERROR → SCANNING (after reconnect)

#### `bot/game/actions.py` — Action Registry & Dispatcher
Maps detected template names to game actions (tap at match center or fixed coordinates).

**ACTION_REGISTRY:**
```python
"btn-tap-plane": GameAction(description="Tap máy bay...", tap_at_match=True)
"btn-collect-reward": GameAction(description="Thu thập reward...", tap_at_match=True)
# Add new entries for new game signals
```

#### `bot/main.py` — Entry Point & Main Loop
Orchestrates modules, runs event loop, handles keyboard controls and graceful shutdown.

**Controls:** `[p]` pause/resume, `[r]` reload templates, `[q]` quit
**Logging:** stderr (INFO) + daily log file (DEBUG)
**Stats:** Printed every 50 loops (taps, uptime, loops/sec)

---

## Data Flow

```
[Device USB] → [ADB screencap]
    ↓
[ScreenCapture.to_array]
    ↓
[TemplateMatcher.find_best] → MatchResult (name, x, y, confidence)
    ↓
[StateMachine.on_match_found] → ACTING
    ↓
[ActionDispatcher.dispatch] → Execute tap action
    ↓
[StateMachine.on_action_done] → SCANNING
    ↓
[Loop continues]
```

---

## Running the Bot

### Prerequisites
- Python 3.11+
- Android device with USB Debugging enabled
- ADB installed locally or use embedded adbutils
- Dependencies: `pip install -r requirements.txt`

### Quick Start
```bash
python -m bot.main
```

Outputs:
- Logs: `bot/logs/bot-YYYY-MM-DD.log` (debug level)
- Console: INFO level with color

### WiFi ADB Mode (Termux on Android)
For running the bot directly on Android via Termux:
1. See `termux/README.md` for one-time setup and environment configuration
2. Set `ADB_HOST=localhost` and `ADB_PORT=5555` environment variables
3. Run `termux/start-bot.sh` to launch the bot with proper wake-lock and ADB connectivity

This enables running the bot without an external PC.

### Keyboard Controls
- `p` — Pause/resume scanning
- `r` — Reload templates (hot-reload PNG files)
- `q` — Quit gracefully

---

## Directory Structure

```
bot/
├── __init__.py
├── config.py                      # Centralized config
├── main.py                        # Entry point, main loop
├── core/
│   ├── adb_controller.py         # ADB device control (USB + WiFi)
│   ├── screen_capture.py         # PNG → OpenCV array
│   ├── state_machine.py          # 5-state FSM
│   └── template_matcher.py       # OpenCV template match
├── game/
│   └── actions.py                # Action registry & dispatcher
├── logs/                         # Daily log files
└── templates/                    # PNG template images
    ├── btn-tap-plane.png
    ├── btn-collect-reward.png
    └── ...

termux/                           # Android/Termux on-device scripts
├── README.md                     # Setup guide
├── setup.sh                      # One-time environment init
├── start-bot.sh                  # Run bot with wake-lock + ADB
└── boot.sh                       # Termux:Boot auto-start
```

---

## Adding New Game Signals

1. **Capture template:** Screenshot the button/signal from the game
2. **Save PNG:** Place in `bot/templates/SIGNAL_NAME.png` (grayscale, 50×50 to 200×200 px recommended)
3. **Register action:** Add entry to `ACTION_REGISTRY` in `bot/game/actions.py`:
   ```python
   "signal-name": GameAction(
       description="What this signal does",
       tap_at_match=True,  # Tap at detected coords, or False + fixed_x/fixed_y for static button
   )
   ```
4. **Reload:** Press `[r]` in running bot, or restart

---

## Error Handling & Resilience

### ADB Reconnection
- On `AdbError`, triggers exponential backoff (2^attempt delay)
- Max 5 attempts, then shutdown
- Preserves state machine across reconnect cycles

### No-Match Behavior
- 3 consecutive no-match loops → WAITING state
- Prevents action spam when no signals visible

### Logging
- DEBUG: Template load, matches, state transitions, ADB commands
- INFO: Bot start/stop, reconnects, stats, keyboard input
- ERROR: ADB failures, unexpected exceptions

---

## Unresolved Questions
- Template matching confidence threshold may need tuning per device resolution
- Consider adding support for multiple template scales (currently 1x only)
