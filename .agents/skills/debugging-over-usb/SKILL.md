---
name: debugging-over-usb
description: Debug a phone running CosmOS from a PC connected over USB.
---
Run from repo root; helpers select sole phone or accept --device PORT; reset serial prompt with Ctrl+C.

python3 .agents/skills/debugging-over-usb/scripts/command.py 'date' — Run command as phone root.
python3 .agents/skills/debugging-over-usb/scripts/command.py --script ./file.sh — Run local shell script; --script - reads stdin; --timeout SECONDS sets wait.
python3 .agents/skills/debugging-over-usb/scripts/logs.py — Show apply log, first-boot log, and current-boot service errors.
logs.py apply / first-boot / services selects log; --lines N sets tail length; --unit NAME adds service journal, repeatable.
python3 .agents/skills/debugging-over-usb/scripts/screenshot.py .artifacts/debug/screen.png — Capture active Wayland screen; --grim PATH supplies matching phone-architecture binary when absent.

Use make deploy for deployment.
