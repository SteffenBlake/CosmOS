#!/usr/bin/env python3
"""Run a shell command or script through the CosmOS USB root console."""
import argparse
from pathlib import Path
import sys

from usb_console import connect_console, positive_integer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', help='Shell command to run on the phone')
    parser.add_argument('--script', type=Path, help='Local shell script; use - to read stdin')
    parser.add_argument('--device', help='USB serial port')
    parser.add_argument('--timeout', type=positive_integer, default=30, help='Response timeout in seconds')
    args = parser.parse_args()
    if (args.command is None) == (args.script is None):
        parser.error('Supply a command or --script.')
    script = args.command
    if args.script is not None:
        script = sys.stdin.read() if str(args.script) == '-' else args.script.read_text()
    with connect_console(args.device) as console:
        print(console.run(script, timeout=args.timeout))


if __name__ == '__main__':
    main()
