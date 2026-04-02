#!/data/data/com.termux/files/usr/bin/bash
# termux/boot.sh — Termux:Boot auto-start entry point
# Copy/symlink this to ~/.termux/boot/boot-bot-woa.sh

BOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# Wait for system services (WiFi, Wireless Debug) to initialize
sleep 15

# Start bot (start-bot.sh handles wake-lock + adb connect + tmux)
exec bash "$BOT_DIR/termux/start-bot.sh"
