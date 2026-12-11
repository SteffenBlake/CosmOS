#!/usr/bin/env python3
"""Deploy the built wizard and repository to a running Cosmo Linux system over USB."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess
import tarfile
import time

from linux_device import (
    require_installation_shell,
    PhoneUsbConsole,
    discover_compatible_usb_ports,
)

GATEWAY = '10.42.0.1'
PHONE_ADDRESS = '10.42.0.2'
PROFILE = 'cosmos-usb'


def find_usb_network_interface(port):
    tty = (Path('/sys/class/tty') / Path(port).name).resolve()
    for parent in (tty, *tty.parents):
        if not (parent / 'idVendor').exists():
            continue
        interfaces = list(parent.glob('*/net/*'))
        if len(interfaces) == 1:
            return interfaces[0].name
        break
    raise SystemExit('Cannot identify the phone USB network interface.')


def configure_host_usb_profile(interface):
    profiles = subprocess.check_output(['nmcli', '-g', 'NAME', 'connection', 'show'], text=True)
    if PROFILE not in profiles.splitlines():
        subprocess.run(
            [
                'nmcli', 'connection', 'add', 'type', 'ethernet', 'ifname', interface,
                'con-name', PROFILE, 'ipv4.method', 'shared', 'ipv4.addresses', GATEWAY + '/24',
                'ipv6.method', 'disabled',
            ],
            check=True,
        )
    else:
        subprocess.run(['nmcli', 'connection', 'modify', PROFILE, 'connection.interface-name', interface], check=True)


def configure_phone_usb_network(console):
    script = f'''set -e
busybox ip link set usb0 up
busybox ip -4 addr show usb0 | grep -q 'inet {PHONE_ADDRESS}/24' ||
    busybox ip addr add {PHONE_ADDRESS}/24 dev usb0
busybox ip route replace default via {GATEWAY} dev usb0
printf 'nameserver {GATEWAY}\\n' > /etc/resolv.conf
'''
    console.run(script)


def require_phone_internet_access(console):
    console.run('''
curl --fail --silent --show-error --location --connect-timeout 5 --max-time 15 \
    --head https://deb.debian.org/ > /dev/null
''')


def filter_bundle_member(info):
    parts = Path(info.name).parts
    if len(parts) > 1 and parts[1] in {'build', 'out', 'device', '.artifacts'}:
        return None
    if '__pycache__' in parts or 'obj' in parts:
        return None
    if len(parts) > 3 and parts[1:4] == ('src', 'Setup', 'bin'):
        return None
    return info


def create_bundle(user_config):
    output = Path('.artifacts/deploy/cosmos.tar.gz')
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    output.parent.chmod(0o700)
    output.touch(mode=0o600, exist_ok=True)
    output.chmod(0o600)
    with tarfile.open(output, 'w:gz', compresslevel=1) as archive:
        archive.add('.', arcname='repository', filter=filter_bundle_member)
        archive.add('out/wizard/cosmos-setup', arcname='cosmos-setup')
        archive.add('tools/deploy-on-device.sh', arcname='deploy-on-device.sh')
        if user_config.is_file():
            archive.add(user_config, arcname='nvim-user.lua')
    return output


def read_deployment_log_protocol(console, offset):
    return console.run(f'''python3 - <<'PYTHON'
from pathlib import Path
log = Path('/var/log/cosmos-deploy.log').read_bytes()
print(log[{offset}:].decode(errors='replace'), end='')
print('\\nCOSMOS_LOG_OFFSET=' + str(len(log)))
status = Path('/run/cosmos-deploy.status')
if status.exists():
    print('COSMOS_DEPLOY_STATUS=' + status.read_text().strip())
PYTHON''')


def parse_deployment_log_protocol(result):
    offset = None
    status = None
    output_lines = []
    for line in result.splitlines():
        if line.startswith('COSMOS_LOG_OFFSET='):
            offset = int(line.split('=', 1)[1])
        elif line.startswith('COSMOS_DEPLOY_STATUS='):
            status = int(line.split('=', 1)[1])
        elif line:
            output_lines.append(line)
    if offset is None:
        raise SystemExit('Deployment log response is missing its offset marker.')
    return offset, status, output_lines


def require_successful_deployment(status):
    if status:
        raise SystemExit(f'Deployment failed with status {status}; see /var/log/cosmos-deploy.log on the phone.')


def follow_deployment(console):
    offset = 0
    while True:
        result = read_deployment_log_protocol(console, offset)
        offset, status, output_lines = parse_deployment_log_protocol(result)
        for line in output_lines:
            print(line, flush=True)
        if status is not None:
            require_successful_deployment(status)
            return
        time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device')
    parser.add_argument('--version', default='dev')
    config_home = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
    parser.add_argument('--user-config', type=Path, default=config_home / 'cosmos/nvim.lua')
    args = parser.parse_args()
    devices = discover_compatible_usb_ports()
    port = args.device
    if port is None and len(devices) == 1:
        port = devices[0]
    if port not in devices:
        raise SystemExit('Connect one Cosmo running Linux, or select it with make deploy DEVICE=/dev/ttyACM…')
    bundle = create_bundle(args.user_config)
    with PhoneUsbConsole(port) as console:
        require_installation_shell(console)
        interface = find_usb_network_interface(port)
        configure_host_usb_profile(interface)
        subprocess.run(['nmcli', 'connection', 'up', PROFILE], check=True)
        configure_phone_usb_network(console)
        require_phone_internet_access(console)
        target = '/tmp/cosmos-deploy.tar.gz'
        console.transfer_file(bundle, target, f'install -m 600 /dev/null {target}')
        console.run(f'''set -e
mkdir -p /tmp/cosmos-deploy
tar -xzf {target} -C /tmp/cosmos-deploy
rm -f /run/cosmos-deploy.status
COSMOS_DEPLOY_VERSION={shlex.quote(args.version)} nohup setsid bash /tmp/cosmos-deploy/deploy-on-device.sh \\
    /tmp/cosmos-deploy > /var/log/cosmos-deploy.log 2>&1 < /dev/null &
printf '%s\\n' "$!" > /run/cosmos-deploy.pid
''')
        try:
            follow_deployment(console)
        except KeyboardInterrupt:
            console.run('kill -TERM -- "-$(cat /run/cosmos-deploy.pid)" || true')
            raise SystemExit('Deployment cancelled; the remote installer and its child processes were stopped.')
        console.run('rm -rf /tmp/cosmos-deploy /tmp/cosmos-deploy.tar.gz')


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f'Deployment command failed: {error.cmd}')
