#!/usr/bin/env python3
"""Capture the CosmOS Wayland screen through its USB serial console."""
import argparse
import base64
from pathlib import Path
import shlex
import sys

REPOSITORY = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPOSITORY / 'tools'))
from linux_device import (
    require_installation_shell,
    PhoneUsbConsole,
    discover_compatible_usb_ports,
)


def select_port(requested):
    ports = discover_compatible_usb_ports()
    if requested in ports:
        return requested
    if requested:
        raise SystemExit(f'CosmOS USB console unavailable: {requested}')
    if len(ports) != 1:
        raise SystemExit(f'Expected one CosmOS USB console; use --device to select from: {ports}')
    return ports[0]


def capture(console, directory, grim_binary):
    grim = console.run('command -v grim || true')
    if not grim:
        if grim_binary is None:
            raise SystemExit('grim is absent on the phone; supply --grim with a matching phone-architecture binary.')
        grim = directory + '/grim'
        console.run('touch ' + shlex.quote(grim))
        console.transfer_file(grim_binary, grim)
        console.run('chmod 755 ' + shlex.quote(grim))
    screenshot = directory + '/screen.png'
    console.run(f'''set -e
source /etc/cosmos/account.env
runtime="/run/user/$(id -u "$COSMOS_USER")"
displays=()
for socket in "$runtime"/wayland-*; do
    if [[ -S $socket ]]; then
        displays+=("${{socket##*/}}")
    fi
done
if (( ${{#displays[@]}} != 1 )); then
    echo 'Expected one active Wayland display for the configured CosmOS user.' >&2
    exit 1
fi
chmod 755 {shlex.quote(directory)}
runuser -u "$COSMOS_USER" -- env XDG_RUNTIME_DIR="$runtime" \\
    WAYLAND_DISPLAY="${{displays[0]}}" {shlex.quote(grim)} - > {shlex.quote(screenshot)}
''', timeout=30)
    return base64.b64decode(console.run('base64 -w0 ' + shlex.quote(screenshot), timeout=60))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='Destination PNG on this PC')
    parser.add_argument('--device', help='USB serial port; automatically selected when only one is connected')
    parser.add_argument('--grim', type=Path, help='Local grim binary built for the phone, used if grim is absent there')
    args = parser.parse_args()
    with PhoneUsbConsole(select_port(args.device)) as console:
        require_installation_shell(console)
        directory = console.run('mktemp -d /tmp/cosmos-screenshot-XXXXXX')
        try:
            png = capture(console, directory, args.grim)
        finally:
            console.run('rm -rf -- ' + shlex.quote(directory))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(png)
    print(args.output.resolve())


if __name__ == '__main__':
    main()
