#!/usr/bin/env python3
"""Acquire bootstrap metadata from the selected connected phone."""
import os

from linux_device import (
    require_installation_shell,
    PhoneUsbConsole,
    discover_compatible_usb_ports,
    validate_boot_data_for_device,
)
from phone import acquire_boot_metadata, select_phone


def main():
    selected = os.environ.get('DEVICE', '')
    ports = discover_compatible_usb_ports()
    if selected.startswith('/dev/') or (not selected and len(ports) == 1):
        port = selected or ports[0]
        if port not in ports:
            raise SystemExit('The selected Linux USB console is unavailable.')
        with PhoneUsbConsole(port) as console:
            require_installation_shell(console)
            validate_boot_data_for_device(console)
        return
    if selected:
        os.environ['ANDROID_SERIAL'] = selected
    serial = select_phone()
    acquire_boot_metadata(serial)


if __name__ == '__main__':
    main()
