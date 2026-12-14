"""Discover and prepare the CosmOS USB root console."""
from contextlib import contextmanager
import os
from pathlib import Path
import select
import sys
import time

REPOSITORY = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPOSITORY / 'tools'))
from linux_device import PhoneUsbConsole, discover_compatible_usb_ports


def select_port(requested):
    ports = discover_compatible_usb_ports()
    if requested in ports:
        return requested
    if requested:
        raise SystemExit(f'CosmOS USB console unavailable: {requested}')
    if len(ports) != 1:
        raise SystemExit(f'Expected one CosmOS USB console; use --device to select from: {ports}')
    return ports[0]


def reset_prompt(console):
    console.send_bytes(b'\x03\n')
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        if not select.select([console.terminal_fd], [], [], 0.2)[0]:
            break
        if not os.read(console.terminal_fd, 65536):
            raise SystemExit('CosmOS USB console disconnected.')
    console.received_bytes.clear()


def require_root_console(console):
    try:
        user_id = console.run('id -u', timeout=5)
    except SystemExit:
        reset_prompt(console)
        user_id = console.run('id -u', timeout=5)
    if user_id != '0':
        raise SystemExit('Connect to the CosmOS root USB debug shell.')


@contextmanager
def connect_console(device):
    with PhoneUsbConsole(select_port(device)) as console:
        reset_prompt(console)
        require_root_console(console)
        yield console


def positive_integer(text):
    value = int(text)
    if value < 1:
        raise ValueError('Expected a positive integer.')
    return value
