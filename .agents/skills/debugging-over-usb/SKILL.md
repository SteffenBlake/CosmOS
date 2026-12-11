---
name: debugging-over-usb
description: Debug a phone running CosmOS from a PC connected to it over USB.
---
Run `python3 .agents/skills/debugging-over-usb/scripts/screenshot.py .artifacts/debug/screen.png` (add `--device PORT` to select a phone or `--grim PATH` to supply its architecture's grim binary) to capture the active Wayland screen as the configured user through the USB root console and copy the PNG to the PC.
