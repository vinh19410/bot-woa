# Running bot-woa on Android (Termux + Local ADB)

Run the game bot 24/7 on your Android phone — no PC or USB cable needed.

## Prerequisites

- Android 13 or 14 (non-root)
- ~500MB free storage
- Apps from F-Droid:
  - [Termux](https://f-droid.org/packages/com.termux/)
  - [Termux:Boot](https://f-droid.org/packages/com.termux.boot/)
  - [Termux:API](https://f-droid.org/packages/com.termux.api/)

> **Do NOT use Play Store Termux** — it is deprecated and packages fail.

## 1. Install & Setup

Open Termux and run:

    # Clone repo (or transfer via file manager)
    git clone <your-repo-url> ~/bot-woa
    cd ~/bot-woa

    # Run one-time setup
    bash termux/setup.sh

This installs Python, OpenCV, ADB tools, and all dependencies (~10 min).

## 2. Pair ADB (One-Time)

1. Go to **Settings → Developer Options → Wireless Debugging**
2. Toggle **ON**, tap **Pair device with pairing code**
3. Note the **IP:Port** and **Pairing code** shown
4. In Termux, run:

       adb pair 127.0.0.1:<PAIR_PORT> <PAIR_CODE>

   Example: `adb pair 127.0.0.1:37845 482916`

5. You should see: `Successfully paired to 127.0.0.1:<PORT>`
6. Accept the "Allow USB debugging" dialog if it appears

> You only need to pair once. After pairing, just `adb connect` works.

## 3. Start the Bot

    cd ~/bot-woa
    bash termux/start-bot.sh

This will:
- Acquire wake-lock (keeps CPU alive)
- Connect ADB to localhost
- Start bot in a tmux session

### Managing the Bot

    tmux attach -t gamebot        # View bot output
    # Press Ctrl+B then D         # Detach (bot keeps running)
    tmux kill-session -t gamebot  # Stop bot

### Bot Controls (inside tmux)
- `p` — Pause/resume
- `r` — Reload templates
- `q` — Quit gracefully

## 4. Auto-Start on Boot (Optional)

    mkdir -p ~/.termux/boot
    ln -sf ~/bot-woa/termux/boot.sh ~/.termux/boot/boot-bot-woa.sh

Open Termux:Boot app once to activate it.
After phone restart, bot auto-starts after ~15s delay.

## 5. Battery Optimization (IMPORTANT)

To prevent Android from killing Termux in background:

1. **Settings → Apps → Termux → Battery → Unrestricted**
2. **Settings → Battery → Battery Saver → OFF** (or exclude Termux)

Without this, Android may kill the bot after 10-30 minutes.

## Troubleshooting

### "No ADB devices found"
- Check Wireless Debugging is ON in Developer Options
- Re-run: `adb connect 127.0.0.1:5555`
- If port changed: check Developer Options for new port

### "adb connect failed"
- Re-pair: repeat Step 2 above
- Make sure WiFi is connected (Wireless Debug needs network)

### Bot stops when screen turns off
- Verify wake-lock: `termux-wake-lock` (should show lock icon in notification)
- Verify battery optimization is disabled (Step 5)

### OpenCV import error
- Must use `pkg install python3-opencv` (NOT pip)
- If reinstalling: `pkg install -y python3-opencv`

### tmux session disappeared
- Check if bot crashed: `tmux ls`
- Restart: `bash termux/start-bot.sh`
- Check logs: `cat logs/bot-*.log | tail -50`
