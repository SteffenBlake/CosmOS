#!/usr/bin/env python3
"""Receive an exact image byte count over a raw terminal and flush its destination."""
import os
import select
import sys
import termios
import tty


def write_all(output, data):
    view = memoryview(data)
    while view:
        written = os.write(output, view)
        if written <= 0:
            raise RuntimeError('Transfer destination stopped accepting data')
        view = view[written:]


def receive_and_flush_bytes(terminal, output, remaining):
    while remaining:
        if not select.select([terminal], [], [], 30)[0]:
            raise RuntimeError('SD transfer timed out; card is incomplete')
        data = os.read(terminal, min(1048576, remaining))
        if not data:
            raise RuntimeError('USB disconnected; card is incomplete')
        write_all(output, data)
        remaining -= len(data)
    os.fsync(output)


def receive_image(terminal, target, size, ready_marker):
    output = os.open(target, os.O_WRONLY)
    try:
        print(ready_marker, flush=True)
        receive_and_flush_bytes(terminal, output, size)
    finally:
        os.close(output)


def main():
    terminal = sys.stdin.fileno()
    saved_terminal_settings = termios.tcgetattr(terminal)
    try:
        tty.setraw(terminal)
        receive_image(terminal, sys.argv[1], int(sys.argv[2]), sys.argv[3])
    finally:
        termios.tcsetattr(terminal, termios.TCSANOW, saved_terminal_settings)


if __name__ == '__main__':
    main()
