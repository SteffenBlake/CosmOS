#!/usr/bin/env python3
"""Select a device, build CosmOS, then erase and write its SD card."""
import argparse
from dataclasses import dataclass
import getpass
import os
from pathlib import Path
import pwd
import re
import shlex
import shutil
import subprocess
import tempfile

import card as host_card
from card import image_size_bytes
import linux_device
from phone import acquire_boot_metadata, discover_sd_cards, require_card, require_root, unmount_card


@dataclass(frozen=True)
class SelectionOption:
    identifier: str
    label: str
    value: dict


def image_path(version):
    return Path(f'out/CosmOS-{version}-arm64.img')


def stream_android_image(source, destination, image_bytes):
    written_bytes = 0
    next_report_bytes = 64 * 1024 * 1024
    while written_bytes < image_bytes:
        block = source.read(min(1024 * 1024, image_bytes - written_bytes))
        if not block:
            raise SystemExit('Image became shorter during writing; card is incomplete.')
        destination.write(block)
        written_bytes += len(block)
        if written_bytes >= next_report_bytes:
            print(f'Written {written_bytes // 1048576} / {image_bytes // 1048576} MiB', flush=True)
            next_report_bytes = written_bytes + 64 * 1024 * 1024
    if source.read(1):
        raise SystemExit('Image grew during writing; card is incomplete.')
    return written_bytes


def burn_android(serial, name, cid, version):
    require_root(serial)
    image = image_path(version)
    image_bytes = image_size_bytes(image)
    card = require_card(serial, name, cid)
    if image_bytes > card['size']:
        raise SystemExit('Image exceeds SD card capacity; nothing written.')
    unmount_card(serial, card)
    require_card(serial, name, cid)
    device = f'/dev/block/{name}'
    # Check SD type and CID in the same remote command that opens the destination.
    command = f'''set -e
      [ "$(cat /sys/block/{name}/device/type)" = SD ]
      [ "$(cat /sys/block/{name}/device/cid)" = {shlex.quote(cid)} ]
      dd of={device} bs=1048576
      sync
    '''
    print(f'Writing {image} to phone SD card {device} over USB...', flush=True)
    writer_command = ['adb', '-s', serial, 'shell', '-T', shlex.join(['su', '-c', command])]
    process = subprocess.Popen(writer_command, stdin=subprocess.PIPE)
    try:
        with image.open('rb') as source:
            written = stream_android_image(source, process.stdin, image_bytes)
        process.stdin.close()
        if process.wait() != 0:
            raise SystemExit('SD write failed. Do not use the incomplete installation card.')
        if written != image_bytes:
            raise SystemExit('Image size changed during writing; card is incomplete.')
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()
    # Recovery discovers the newly written partition table when the phone reboots.
    print('SD card written and flushed. Reboot into Planet recovery to use the installer.')


def discover_android_devices():
    available = []
    if shutil.which('adb'):
        listing = subprocess.check_output(['adb', 'devices', '-l'], text=True)
        for line in listing.splitlines()[1:]:
            fields = line.split()
            if len(fields) >= 2 and fields[1] == 'device' and 'device:Cosmo_Communicator' in fields[2:]:
                available.append(dict(kind='android', id=fields[0], label=f'Android: {line.strip()}'))
    return available


def discover_linux_devices():
    available = []
    for port in linux_device.discover_compatible_usb_ports():
        available.append(dict(kind='linux', id=port, label=f'Linux USB console: {port}'))
    return available


def discover_card_readers():
    available = []
    for disk in host_card.eligible_removable_disks():
        size_gib = int(disk['size']) / 2**30
        label = f"Card reader: {disk['path']} {size_gib:.1f} GiB {disk.get('model') or ''}"
        available.append(dict(kind='card', id=disk['path'], disk=disk, label=label))
    return available


def discover_installation_devices():
    return discover_android_devices() + discover_linux_devices() + discover_card_readers()


def select_option(options, *, selection_name, setting_name, heading, defaults=False, identifier=None):
    """Select an option by identifier, sole default, or numbered prompt."""
    if identifier:
        matches = [option.value for option in options if option.identifier == identifier]
        if len(matches) != 1:
            raise SystemExit(f'{setting_name} does not identify one available {selection_name}.')
        return matches[0]
    if defaults:
        if len(options) != 1:
            raise SystemExit(f'Multiple options found; set {setting_name} explicitly with DEFAULTS=1.')
        return options[0].value
    print(heading, flush=True)
    for number, option in enumerate(options, 1):
        print(f'  {number}. {option.label}', flush=True)
    prompt_label = selection_name[0].upper() + selection_name[1:]
    answer = input(f'{prompt_label} number (default: 1): ').strip() or '1'
    if not answer.isdecimal() or not 1 <= int(answer) <= len(options):
        raise SystemExit(f'Invalid {selection_name} selection.')
    return options[int(answer) - 1].value


def select_device(available, defaults=False, identifier=None):
    if not available:
        raise SystemExit(
            'No devices found. Connect an authorized Android phone, '
            'a Cosmo Linux USB console, or a card reader.'
        )
    return select_option(
        [SelectionOption(device['id'], device['label'], device) for device in available],
        selection_name='device',
        setting_name='DEVICE',
        heading='Connected devices:',
        defaults=defaults,
        identifier=identifier,
    )


def select_card(available, prefix, defaults=False, name=None):
    if not available:
        raise SystemExit('No SD card detected in the selected device. Insert a microSD card and retry.')
    options = [
        SelectionOption(card['name'], f"{prefix}{card['name']}  {card['size'] / 2**30:.1f} GiB", card)
        for card in available
    ]
    return select_option(
        options,
        selection_name='SD card',
        setting_name='CARD',
        heading='SD cards in the selected device:',
        defaults=defaults,
        identifier=name,
    )


def confirm_sd_card_erasure(target, defaults=False):
    if defaults:
        print(f'DEFAULTS=1: erasing SD card {target}.', flush=True)
        return
    if input(f'Erase all contents of the SD card? Type ERASE {target}: ').strip() != f'ERASE {target}':
        raise SystemExit('Cancelled; nothing written.')


def burn_linux(port, name, cid, version):
    image = image_path(version)
    image_bytes = image_size_bytes(image)
    with linux_device.PhoneUsbConsole(port) as console:
        linux_device.require_installation_shell(console)
        linux_device.validate_boot_data_for_device(console)
        card = linux_device.require_card(console, name, cid)
        if image_bytes > card['size']:
            raise SystemExit('Image exceeds SD card capacity; nothing written.')
        linux_device.unmount_card(console, name)
        linux_device.require_card(console, name, cid)
        print(f'Writing {image} to Linux SD card /dev/{name} over USB...', flush=True)
        console.write_image(image, name, cid)
    print('SD card written and flushed. Reboot into Planet recovery to use the installer.')


def require_installation_access(device):
    if device['kind'] == 'android':
        require_root(device['id'])
    elif device['kind'] == 'linux':
        with linux_device.PhoneUsbConsole(device['id']) as console:
            linux_device.require_installation_shell(console)


def discover_installation_cards(device):
    if device['kind'] == 'android':
        return discover_sd_cards(device['id'])
    if device['kind'] == 'linux':
        with linux_device.PhoneUsbConsole(device['id']) as console:
            return linux_device.discover_sd_cards(console)
    return [device['disk']]


def select_installation_card(device, available, defaults=False, card_name=None):
    if device['kind'] == 'card':
        return available[0]
    prefix = '/dev/block/' if device['kind'] == 'android' else '/dev/'
    return select_card(available, prefix, defaults, card_name)


def installation_card_path(device, card):
    if device['kind'] == 'card':
        return device['id']
    prefix = '/dev/block/' if device['kind'] == 'android' else '/dev/'
    return prefix + card['name']


def acquire_or_validate_boot_metadata(device):
    if device['kind'] == 'android':
        acquire_boot_metadata(device['id'])
    elif device['kind'] == 'linux':
        with linux_device.PhoneUsbConsole(device['id']) as console:
            linux_device.require_installation_shell(console)
            linux_device.validate_boot_data_for_device(console)
    else:
        linux_device.validate_cached_boot_data()


def write_installation_target(device, selected, sequence, version, env):
    if device['kind'] == 'card':
        current = host_card.resolve_disk(device['id'])
        if current['size'] != selected['size'] or host_card.disk_sequence(device['id']) != sequence:
            raise SystemExit('Selected card reader changed during the build; stopped.')
        print('Writing a card attached to this computer requires administrator access.', flush=True)
        subprocess.run(
            [
                'sudo', *(['-n'] if env.get('DEFAULTS') == '1' else []),
                'make', 'burn-card', f"DEVICE={device['id']}",
                f'DISK_SEQUENCE={sequence}', f'VERSION={version}',
            ],
            check=True,
        )
    else:
        target = 'burn-phone' if device['kind'] == 'android' else 'burn-linux'
        subprocess.run(
            [
                'make', target, f"DEVICE={device['id']}", f"CARD={selected['name']}",
                f"CARD_CID={selected['cid']}", f'VERSION={version}',
            ],
            env=env,
            check=True,
        )


def prompt_administrator_password():
    password = getpass.getpass('Administrator password (default: cosmos): ')
    if not password:
        return 'cosmos'
    if password != getpass.getpass('Confirm administrator password: '):
        raise SystemExit('Passwords do not match; nothing written.')
    return password


def resolve_installation_credentials(defaults):
    username = os.environ.get('COSMOS_USERNAME', 'cosmos')
    if not defaults:
        username = input(f'Username (default: {username}): ').strip() or username
    password_file = os.environ.get('PASSWORD_FILE', '')
    if password_file:
        return username, Path(password_file).read_text().rstrip('\n')
    if defaults:
        return username, 'cosmos'
    return username, prompt_administrator_password()


def install(args):
    username, password = resolve_installation_credentials(args.defaults)
    device = select_device(discover_installation_devices(), args.defaults, args.device)
    require_installation_access(device)
    available_cards = discover_installation_cards(device)
    selected = select_installation_card(device, available_cards, args.defaults, args.card)
    sequence = host_card.disk_sequence(device['id']) if device['kind'] == 'card' else None
    confirm_sd_card_erasure(installation_card_path(device, selected), args.defaults)
    acquire_or_validate_boot_metadata(device)
    env = os.environ.copy()
    env['COSMOS_USERNAME'] = username
    env['DEFAULTS'] = '1' if args.defaults else '0'
    if device['kind'] == 'android':
        env['ANDROID_SERIAL'] = device['id']
    Path('.artifacts').mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir='.artifacts', prefix='install-password-') as secret:
        secret.write(password + '\n')
        secret.flush()
        env['PASSWORD_FILE'] = str(Path(secret.name).resolve())
        subprocess.run(
            [
                'make', 'build', f'VERSION={args.version}', 'DEVICE_SOURCE=cached',
                f'COSMOS_USERNAME={username}', f"PASSWORD_FILE={env['PASSWORD_FILE']}",
            ],
            env=env, check=True,
        )
        write_installation_target(device, selected, sequence, args.version, env)


def restore_invoking_user():
    # Restore the invoking user's identity and ADB environment after sudo.
    if os.geteuid() == 0 and 'SUDO_UID' in os.environ:
        account = pwd.getpwuid(int(os.environ['SUDO_UID']))
        os.initgroups(account.pw_name, account.pw_gid)
        os.setgid(account.pw_gid)
        os.setuid(account.pw_uid)
        os.environ.update(HOME=account.pw_dir, USER=account.pw_name, LOGNAME=account.pw_name)


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'burn-android', 'burn-linux'])
    parser.add_argument('--version', default='dev')
    parser.add_argument(
        '--defaults',
        action='store_true',
        help='Use defaults and erase the selected SD card without prompts',
    )
    parser.add_argument('--device')
    parser.add_argument('--card')
    parser.add_argument('--cid')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9._-]+', args.version):
        raise SystemExit('Invalid VERSION.')
    return args


def dispatch(args):
    if args.action == 'install':
        install(args)
    elif not all((args.device, args.card, args.cid)):
        raise SystemExit('Use make install to select the phone and SD card before writing.')
    elif args.action == 'burn-linux':
        burn_linux(args.device, args.card, args.cid, args.version)
    else:
        burn_android(args.device, args.card, args.cid, args.version)


def main():
    restore_invoking_user()
    dispatch(parse_arguments())


if __name__ == '__main__':
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        raise SystemExit('\nCancelled. If writing had begun, the card must be written again.')
    except (subprocess.CalledProcessError, BrokenPipeError) as error:
        raise SystemExit(f'Installation stopped: {error}')
