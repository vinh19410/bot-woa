#!/data/data/com.termux/files/usr/bin/bash
# termux/start-bot.sh — Start bot in tmux session with wake-lock
set -e

BOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SESSION_NAME="gamebot"
ADB_TARGET="${ADB_HOST:-127.0.0.1}:${ADB_PORT:-5555}"

# Acquire wake-lock (keeps CPU alive when screen off)
termux-wake-lock 2>/dev/null || echo "WARN: termux-wake-lock failed (install Termux:API)"

# Connect ADB to local Wireless Debug
echo "Connecting ADB to ${ADB_TARGET}..."
adb connect "$ADB_TARGET"

# Check connection
adb -s "$ADB_TARGET" shell echo "ADB OK" 2>/dev/null || {
    echo "ERROR: ADB connection failed. Is Wireless Debugging enabled?"
    echo "  Settings → Developer Options → Wireless Debugging → ON"
    exit 1
}

# Start or attach tmux session
if tmux has-session -t "$SESSION_NAME" 2>/dev/null; then
    echo "Session '$SESSION_NAME' already running. Attaching..."
    tmux attach -t "$SESSION_NAME"
else
    echo "Starting bot in tmux session '$SESSION_NAME'..."
    cd "$BOT_DIR"
    tmux new-session -d -s "$SESSION_NAME" \
        "ADB_HOST=${ADB_HOST:-127.0.0.1} ADB_PORT=${ADB_PORT:-5555} python3 -m bot.main; echo 'Bot exited. Press Enter to close.'; read"
    echo "Bot started. Use: tmux attach -t $SESSION_NAME"
fi
