#!/data/data/com.termux/files/usr/bin/bash
# termux/setup.sh — One-time Termux environment setup for bot-woa
set -e

# Guard: must run inside Termux on Android
if [ -z "$TERMUX_VERSION" ]; then
  echo "ERROR: This script must be run inside Termux on Android."
  echo "       It uses 'pkg' (Termux package manager), not apt/brew."
  echo "       For non-Termux environments, use: pip install opencv-python-headless"
  exit 1
fi

echo "=== bot-woa Termux Setup ==="

# Update package repos
pkg update -y && pkg upgrade -y

# Install system packages
# python3-opencv installs OpenCV + numpy as Termux packages (pip fails on ARM64)
pkg install -y \
    python \
    python3-opencv \
    android-tools \
    tmux \
    termux-api \
    git

# Install Python dependencies (excluding opencv-python and numpy — installed via pkg)
pip install --upgrade pip
pip install \
    adbutils>=2.8.0 \
    Pillow>=10.0.0 \
    loguru>=0.7.0

echo ""
echo "=== Setup complete ==="
echo "Next steps:"
echo "  1. Enable Wireless Debugging in Developer Options"
echo "  2. Run: adb pair 127.0.0.1:<PAIR_PORT> <PAIR_CODE>"
echo "  3. Run: bash termux/start-bot.sh"
