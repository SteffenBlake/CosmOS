#!/usr/bin/env python3
"""Select a connected Cosmo and read the boot metadata needed for packaging."""
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

DEVICE_ARTIFACTS = Path('.artifacts/device')


def adb(serial, *args):
    return subprocess.run(['adb', '-s', serial, *args], capture_output=True, check=True).stdout


def replace_private_file_if_changed(path, data):
    if not path.exists() or path.read_bytes() != data:
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_bytes(data)
        temporary.chmod(0o600)
        temporary.replace(path)


def discover_authorized_android_phones():
    if not shutil.which('adb'):
        raise SystemExit('Missing adb; install it before selecting a phone.')
    listing = subprocess.check_output(['adb', 'devices', '-l'], text=True)
    devices = []
    for line in listing.splitlines()[1:]:
        fields = line.split()
        if len(fields) >= 2 and fields[1] == 'device':
            devices.append((fields[0], ' '.join(fields[2:])))
    return devices, listing


def select_phone():
    devices, listing = discover_authorized_android_phones()
    if not devices:
        raise SystemExit(
            'No authorized Android phone connected. Connect USB, unlock Android '
            'and approve USB debugging.\n' + listing
        )
    print('Connected phones:', flush=True)
    for number, (serial, description) in enumerate(devices, 1):
        print(f'  {number}. {serial} {description}', flush=True)
    selected = os.environ.get('ANDROID_SERIAL')
    if selected:
        if selected not in [item[0] for item in devices]:
            raise SystemExit('ANDROID_SERIAL does not identify an authorized connected phone.')
    else:
        answer = input('Phone number (default: 1): ').strip() or '1'
        if not answer.isdecimal() or not 1 <= int(answer) <= len(devices):
            raise SystemExit('Invalid phone selection.')
        selected = devices[int(answer) - 1][0]
    return selected


def read_phone_boot_identity(serial):
    model = adb(serial, 'shell', 'getprop ro.product.model').decode().strip()
    android_build = adb(serial, 'shell', 'getprop ro.build.display.id').decode().strip()
    if model != 'Cosmo_Communicator' or not android_build:
        raise SystemExit('Selected phone is not an identified Cosmo Communicator.')
    return dict(model=model, android_build=android_build, serial=serial)


def cached_boot_data_matches(identity):
    identity_path = DEVICE_ARTIFACTS / 'identity.json'
    if not identity_path.exists() or json.loads(identity_path.read_text()) != identity:
        return False
    return all(
        (DEVICE_ARTIFACTS / name).is_file() and (DEVICE_ARTIFACTS / name).stat().st_size
        for name in ('dtbo.img', 'live.dtb', 'live.dts')
    )


def read_boot_blob(serial, name, command, magic_bytes):
    result = subprocess.run(['adb', '-s', serial, 'exec-out', command], capture_output=True)
    if result.returncode == 0 and result.stdout.startswith(magic_bytes):
        return result.stdout
    privileged_command = ['adb', '-s', serial, 'exec-out', shlex.join(['su', '-c', command])]
    result = subprocess.run(privileged_command, capture_output=True)
    if result.returncode or not result.stdout.startswith(magic_bytes):
        raise SystemExit(
            f'Cannot read {name} from the selected phone. Android protects this data; '
            'an existing rooted Android session with su access is required.'
        )
    return result.stdout


def decompile_device_tree(device_tree_bytes):
    with tempfile.TemporaryDirectory() as directory:
        blob = Path(directory) / 'live.dtb'
        blob.write_bytes(device_tree_bytes)
        return subprocess.check_output(['dtc', '-q', '-I', 'dtb', '-O', 'dts', str(blob)])


def save_boot_metadata(identity, data):
    DEVICE_ARTIFACTS.mkdir(parents=True, exist_ok=True, mode=0o700)
    DEVICE_ARTIFACTS.chmod(0o700)
    identity_path = DEVICE_ARTIFACTS / 'identity.json'
    # Identity is written last, so interrupted collection cannot validate mixed device data.
    identity_path.unlink(missing_ok=True)
    for name, contents in data.items():
        replace_private_file_if_changed(DEVICE_ARTIFACTS / name, contents)
    replace_private_file_if_changed(identity_path, (json.dumps(identity, indent=2) + '\n').encode())


def acquire_boot_metadata(serial):
    if not shutil.which('dtc'):
        raise SystemExit('Missing dtc; install it before acquiring boot metadata.')
    identity = read_phone_boot_identity(serial)
    if cached_boot_data_matches(identity):
        print('Using saved boot data for this phone and Android build.')
        return
    dtbo_command = '''for partition in /dev/block/by-name/dtbo /dev/block/platform/bootdevice/by-name/dtbo; do
    if [ -e "$partition" ]; then
        cat "$partition"
        exit $?
    fi
done
exit 1'''
    data = {
        'dtbo.img': read_boot_blob(serial, 'dtbo.img', dtbo_command, b'\xd7\xb7\xab\x1e'),
        'live.dtb': read_boot_blob(serial, 'live.dtb', 'cat /sys/firmware/fdt', b'\xd0\x0d\xfe\xed'),
    }
    data['live.dts'] = decompile_device_tree(data['live.dtb'])
    save_boot_metadata(identity, data)
    print(f'Boot data saved in {DEVICE_ARTIFACTS}/')


def run_as_root(serial, command):
    return adb(serial, 'shell', '-T', shlex.join(['su', '-c', command])).decode().strip()


def require_root(serial):
    try:
        uid = run_as_root(serial, 'id -u')
    except subprocess.CalledProcessError as error:
        detail = (error.stderr + error.stdout).decode(errors='replace').strip()
        if error.returncode == 13 or 'permission denied' in detail.lower():
            raise SystemExit(
                'Magisk denied root access to the ADB Shell. On the phone, open '
                'Magisk → Superuser and enable Shell (use + to add it if missing), '
                'then rerun make install.'
            ) from None
        if error.returncode == 127 or 'su: not found' in detail.lower():
            raise SystemExit(
                'Root is unavailable. Boot rooted Android V25 and finish Magisk setup, '
                'then enable Shell in Magisk → Superuser and rerun make install.'
            ) from None
        raise SystemExit(f'Could not check phone root access: {detail or str(error)}') from None
    if uid != '0':
        raise SystemExit(
            'The ADB Shell did not receive root access. Enable Shell in '
            'Magisk → Superuser, then rerun make install.'
        )


def discover_sd_cards(serial):
    script = r'''for disk in /sys/block/mmcblk*; do
      [ "$(cat "$disk/device/type" 2>/dev/null)" = SD ] || continue
      name=${disk##*/}
      printf '%s %s %s %s\n' "$name" "$(cat "$disk/size")" "$(cat "$disk/device/cid")" "$(cat "$disk/dev")"
    done'''
    found = []
    for line in run_as_root(serial, script).splitlines():
        fields = line.split()
        if len(fields) != 4:
            raise SystemExit('Could not identify phone SD card.')
        name, sectors, cid, major_minor = fields
        valid_name = re.fullmatch(r'mmcblk[0-9]+', name)
        valid_cid = re.fullmatch(r'[0-9a-fA-F]+', cid)
        if not valid_name or not valid_cid or not sectors.isdecimal():
            raise SystemExit('Unexpected phone SD card identity.')
        found.append(dict(name=name, size=int(sectors) * 512, cid=cid, dev=major_minor))
    return found


def require_card(serial, name, cid):
    card = next((card for card in discover_sd_cards(serial) if card['name'] == name and card['cid'] == cid), None)
    if card is None:
        raise SystemExit('Selected SD card is absent or has changed; stopped.')
    return card


def unmount_card(serial, card):
    # Ask Android's volume manager to release all public volumes on this SD disk.
    partition_script = f'''for partition in /sys/block/{card["name"]}/{card["name"]}p*/dev; do
    [ -f "$partition" ] || continue
    cat "$partition"
done'''
    partitions = run_as_root(serial, partition_script).splitlines()
    volumes = adb(serial, 'shell', 'sm list-volumes all').decode().splitlines()
    for volume in volumes:
        fields = volume.split()
        if fields and fields[0].startswith('public:') and fields[0][7:].replace(',', ':') in partitions:
            run_as_root(serial, 'sm unmount ' + shlex.quote(fields[0]))
    # Refuse a write if any card partition remains mounted in Android's root namespace.
    script = f'''for partition in /sys/block/{card['name']}/{card['name']}p*/dev; do
    [ -f "$partition" ] || continue
    device=$(cat "$partition")
    if awk -v dev="$device" '$3 == dev {{ found=1 }} END {{ exit !found }}' /proc/self/mountinfo; then
        echo 'SD card is still mounted; stopped.' >&2
        exit 1
    fi
done'''
    run_as_root(serial, script)

