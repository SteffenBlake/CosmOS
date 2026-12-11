#!/usr/bin/env python3
"""Timestamp streamed command output as lines arrive."""
from datetime import datetime, timezone
import sys


def main():
    for line in sys.stdin:
        timestamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
        message = line.rstrip('\n')
        print(f'{timestamp} {message}', flush=True)


if __name__ == '__main__':
    main()
