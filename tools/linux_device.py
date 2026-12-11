"""USB serial access to the Cosmo's Linux debug console."""
import base64
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import select
import shlex
import termios
import time
import tty
import uuid

from phone import DEVICE_ARTIFACTS


def read_usb_identity(port):
    resolved = port.resolve()
    for parent in (resolved, *resolved.parents):
        vendor, product = parent / 'idVendor', parent / 'idProduct'
        if vendor.exists() and product.exists():
            return vendor.read_text().strip(), product.read_text().strip()
    return None


def discover_compatible_usb_ports():
    return [
        '/dev/' + port.name
        for port in sorted(Path('/sys/class/tty').glob('ttyACM*'))
        if read_usb_identity(port) == ('0525', 'a4aa')
    ]


class PhoneUsbConsole:
    """Serialize phone shell commands over USB while owning and restoring the host tty."""
    def __init__(self, port_path):
        self.port_path = port_path
        self.terminal_fd = None
        self.saved_terminal_settings = None

    def __enter__(self):
        """Open and lock the host tty, saving its settings until the context closes."""
        try:
            self.terminal_fd = os.open(self.port_path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            fcntl.flock(self.terminal_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.saved_terminal_settings = termios.tcgetattr(self.terminal_fd)
            tty.setraw(self.terminal_fd)
            settings = termios.tcgetattr(self.terminal_fd)
            settings[4] = settings[5] = termios.B115200
            termios.tcsetattr(self.terminal_fd, termios.TCSANOW, settings)
        except PermissionError:
            self.close_terminal()
            raise SystemExit(
                f'Cannot access {self.port_path}. Your account needs access to the USB serial port.'
            ) from None
        except BaseException:
            self.close_terminal()
            raise
        self.received_bytes = bytearray()
        return self

    def restore_terminal_settings(self):
        if self.saved_terminal_settings is not None:
            termios.tcsetattr(self.terminal_fd, termios.TCSANOW, self.saved_terminal_settings)

    def close_terminal(self):
        if self.terminal_fd is None:
            return
        try:
            self.restore_terminal_settings()
        finally:
            os.close(self.terminal_fd)
            self.terminal_fd = None

    def __exit__(self, *args):
        self.close_terminal()

    def send_bytes(self, data, timeout=30):
        view = memoryview(data)
        deadline_seconds = time.monotonic() + timeout
        while view:
            remaining_seconds = deadline_seconds - time.monotonic()
            if remaining_seconds <= 0 or not select.select([], [self.terminal_fd], [], remaining_seconds)[1]:
                raise SystemExit('USB serial write timed out.')
            try:
                count = os.write(self.terminal_fd, view[:16384])
            except BlockingIOError:
                continue
            if count <= 0:
                raise SystemExit('Linux USB console stopped accepting data.')
            view = view[count:]
            deadline_seconds = time.monotonic() + timeout

    def receive_until(self, marker, timeout, failure_marker=None):
        """Consume through marker, or return empty bytes with the failure marker buffered."""
        deadline_seconds = time.monotonic() + timeout
        while marker not in self.received_bytes:
            if failure_marker is not None and failure_marker in self.received_bytes:
                return b''
            remaining_seconds = deadline_seconds - time.monotonic()
            if remaining_seconds <= 0 or not select.select([self.terminal_fd], [], [], remaining_seconds)[0]:
                raise SystemExit(
                    'Linux USB console did not respond. Close other serial terminals '
                    'and check the Cosmo is running Linux.'
                )
            try:
                block = os.read(self.terminal_fd, 65536)
            except BlockingIOError:
                continue
            if not block:
                raise SystemExit('Linux USB console disconnected.')
            self.received_bytes.extend(block)
            if len(self.received_bytes) > 1024 * 1024:
                raise SystemExit('Unexpectedly large response from Linux USB console.')
        end = self.received_bytes.index(marker) + len(marker)
        result = bytes(self.received_bytes[:end])
        del self.received_bytes[:end]
        return result

    def start_remote_command(self, script):
        """Frame one command with UUID-BEGIN/UUID-END:status and restore the remote tty afterward."""
        token = uuid.uuid4().hex
        encoded = base64.b64encode(script.encode()).decode()
        command = (
            f'stty -echo; printf "\\n{token}-BEGIN\\n"; '
            f'bash -c "$(printf %s {encoded} | base64 -d)"; '
            f'rc=$?; stty sane; printf "\\n{token}-END:%s\\n" "$rc"\n'
        )
        self.send_bytes(command.encode())
        return token

    def collect_command_result(self, token, timeout):
        end_marker = ('\n' + token + '-END:').encode()
        response = self.receive_until(end_marker, timeout)
        status = self.receive_until(b'\n', timeout).strip()
        body = response.split(('\n' + token + '-BEGIN').encode(), 1)[-1]
        body = body[:-len(end_marker)].strip().decode(errors='replace')
        if status != b'0':
            raise SystemExit(f'Linux device command failed: {body}')
        return body

    def run(self, script, timeout=30):
        token = self.start_remote_command(script)
        return self.collect_command_result(token, timeout)

    def transfer_file(self, source_path, target_path, preflight_script=""):
        """Run preflight, transfer the measured file bytes, and restore the receiver's tty state."""
        receiver_source = Path(__file__).with_name('serial-receiver.py').read_text()
        file_size_bytes = source_path.stat().st_size
        ready_marker = uuid.uuid4().hex + '-READY'
        script = f'''set -e
{preflight_script}
python3 -c {shlex.quote(receiver_source)} {shlex.quote(target_path)} {file_size_bytes} {ready_marker}
sync
'''
        token = self.start_remote_command(script)
        awaiting_transfer = True
        try:
            if not self.receive_until(ready_marker.encode(), 20, ('\n' + token + '-END:').encode()):
                awaiting_transfer = False
                self.collect_command_result(token, 5)
                raise SystemExit('File receiver exited before accepting the transfer.')
            with source_path.open('rb') as source:
                self.send_file_contents(source, file_size_bytes)
            awaiting_transfer = False
            self.collect_command_result(token, 120)
        except BaseException:
            if not awaiting_transfer:
                raise
            self.wait_for_receiver_cleanup(token)
            raise

    def wait_for_receiver_cleanup(self, token):
        print('Transfer stopped. Waiting for the receiver to release its destination...', flush=True)
        try:
            self.collect_command_result(token, 45)
        except (Exception, SystemExit):
            pass

    def send_file_contents(self, source, file_size_bytes):
        written_bytes = 0
        reported_bytes = 0
        while written_bytes < file_size_bytes:
            block = source.read(min(1024 * 1024, file_size_bytes - written_bytes))
            if not block:
                raise SystemExit('Source file became shorter during transfer; destination is incomplete.')
            self.send_bytes(block)
            written_bytes += len(block)
            if written_bytes - reported_bytes >= 64 * 1024 * 1024:
                print(f'Written {written_bytes // 1048576} / {file_size_bytes // 1048576} MiB', flush=True)
                reported_bytes = written_bytes
        if source.read(1):
            raise SystemExit('Source file grew during transfer; destination is incomplete.')

    def write_image(self, image, name, cid):
        preflight = f'''[ "$(cat /sys/block/{name}/device/type)" = SD ]
[ "$(cat /sys/block/{name}/device/cid)" = {shlex.quote(cid)} ]'''
        self.transfer_file(
            image,
            '/dev/' + name,
            preflight,
        )


def require_installation_shell(console):
    """Require a root shell with the Cosmo Linux boot and root partitions."""
    console.run(
        'test "$(id -u)" = 0 && '
        'test -e /dev/disk/by-partlabel/DEBIAN_KDE && '
        'test -e /dev/disk/by-partlabel/linux',
        timeout=15,
    )


def validate_cached_boot_data():
    for name in ('identity.json', 'dtbo.img', 'live.dtb', 'live.dts'):
        if not (DEVICE_ARTIFACTS / name).is_file() or not (DEVICE_ARTIFACTS / name).stat().st_size:
            raise SystemExit(
                'Saved Cosmo boot data is missing. Run make device with rooted Android connected '
                'once before using Linux or a desktop card reader.'
            )
    identity = json.loads((DEVICE_ARTIFACTS / 'identity.json').read_text())
    if identity.get('model') != 'Cosmo_Communicator' or not identity.get('android_build'):
        raise SystemExit('Saved Cosmo boot identity is invalid.')


def validate_boot_data_for_device(console):
    validate_cached_boot_data()
    expected_dtbo_sha256 = hashlib.sha256((DEVICE_ARTIFACTS / 'dtbo.img').read_bytes()).hexdigest()
    device_dtbo_sha256 = console.run('sha256sum /dev/disk/by-partlabel/dtbo').split()[0]
    if device_dtbo_sha256 != expected_dtbo_sha256:
        raise SystemExit('Linux phone DTBO differs from the saved boot data; stopped.')


def discover_sd_cards(console):
    result = console.run('''for disk in /sys/block/mmcblk*; do
 [ "$(cat "$disk/device/type" 2>/dev/null)" = SD ] || continue
 name=${disk##*/}
 printf '%s %s %s\\n' "$name" "$(cat "$disk/size")" "$(cat "$disk/device/cid")"
done''')
    found = []
    for line in result.splitlines():
        fields = line.split()
        if len(fields) != 3:
            raise SystemExit('Could not identify the Linux SD card.')
        name, sectors, cid = fields
        valid_name = re.fullmatch(r'mmcblk[0-9]+', name)
        valid_cid = re.fullmatch(r'[0-9a-fA-F]+', cid)
        if not valid_name or not valid_cid or not sectors.isdecimal():
            raise SystemExit('Unexpected Linux SD card identity.')
        found.append(dict(name=name, size=int(sectors) * 512, cid=cid))
    return found


def require_card(console, name, cid):
    card = next((item for item in discover_sd_cards(console) if item['name'] == name and item['cid'] == cid), None)
    if card is None:
        raise SystemExit('Selected SD card is absent or has changed; stopped.')
    return card


def unmount_card(console, name):
    console.run(f'''set -e
for part in /dev/{name}p* /dev/{name}; do
 [ -b "$part" ] || continue
 if findmnt -rn -S "$part" >/dev/null; then umount --all-targets "$part"; fi
done
for entry in /sys/block/{name}/dev /sys/block/{name}/{name}p*/dev; do
 [ -r "$entry" ] || continue
 dev=$(cat "$entry")
 if awk -v dev="$dev" '$3 == dev {{ found=1 }} END {{ exit !found }}' /proc/self/mountinfo; then
  echo 'SD card is still mounted; stopped.' >&2; exit 1
 fi
done''')
