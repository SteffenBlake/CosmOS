#!/usr/bin/env python3
"""Synchronize local development packages and configuration to CosmOS over USB."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tarfile
import time

from package_files import calculate_file_sha256, file_identity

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


def prepare_network(console, port):
    result = console.run(
        'if curl -fsIL --connect-timeout 5 --max-time 10 https://deb.debian.org/ >/dev/null 2>&1; '
        'then echo online; else echo offline; fi', timeout=15,
    )
    if result == 'online':
        return
    interface = find_usb_network_interface(port)
    configure_host_usb_profile(interface)
    subprocess.run(['nmcli', 'connection', 'up', PROFILE], check=True)
    configure_phone_usb_network(console)
    require_phone_internet_access(console)


def repository_files():
    directories = [
        'ansible', 'bin', 'stow', 'system/services', 'packaging/apt',
        'sources.lock.json', 'tools/log-output.py',
    ]
    listed = subprocess.check_output(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', *directories],
    ).decode().split('\0')
    upstream = subprocess.check_output(
        ['git', '-C', 'upstream/pennyos', 'ls-files', '-z', '--', 'tools/rootfs/files'],
    ).decode().split('\0')
    listed += ['upstream/pennyos/' + name for name in upstream if name]
    return {
        name: file_identity(Path(name)) for name in sorted(set(listed))
        if name and (Path(name).is_file() or Path(name).is_symlink())
    }


def package_metadata(path):
    fields = subprocess.check_output(
        ['dpkg-deb', '--field', str(path), 'Package', 'Version'], text=True,
    )
    metadata = dict(line.split(': ', 1) for line in fields.splitlines())
    return {
        'name': metadata['Package'], 'version': metadata['Version'],
        'filename': path.name, 'sha256': calculate_file_sha256(path),
    }


def create_manifest():
    packages = {}
    for kind in ('kernel', 'application', 'setup'):
        for name in Path(f'out/{kind}-packages.list').read_text().splitlines():
            path = Path(name)
            packages[path.name] = path
    manifest = {'files': repository_files(), 'packages': [package_metadata(path) for path in packages.values()]}
    return manifest, packages


def prepare_private_deployment_file(filename):
    path = Path('.artifacts/deploy') / filename
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.parent.chmod(0o700)
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    return path


def write_manifest(manifest):
    metadata = prepare_private_deployment_file('manifest.json')
    metadata.write_text(json.dumps(manifest))
    return metadata


def create_bundle(manifest, packages, user_config):
    output = prepare_private_deployment_file('cosmos.tar.gz')
    with tarfile.open(output, 'w:gz', compresslevel=1) as archive:
        for name in manifest['plan']['changed']:
            archive.add(name, arcname='repository/' + name, recursive=False)
        for name in manifest['plan']['packages']:
            archive.add(packages[name], arcname='packages/' + name)
        helpers = (
            'deploy-on-device.sh', 'deploy-run.sh', 'deploy-state.py',
            'deploy-prepare.yml', 'log-output.py', 'package_files.py',
        )
        for name in helpers:
            archive.add('tools/' + name, arcname=name)
        metadata = write_manifest(manifest)
        archive.add(metadata, arcname='manifest.json')
        if user_config.is_file():
            archive.add(user_config, arcname='nvim-user.lua')
    return output


def read_deployment_plan(console, manifest):
    metadata = write_manifest(manifest)
    archive_path = prepare_private_deployment_file('plan.tar')
    with tarfile.open(archive_path, 'w') as archive:
        archive.add(metadata, arcname='manifest.json')
        archive.add('tools/deploy-state.py', arcname='deploy-state.py')
        archive.add('tools/package_files.py', arcname='package_files.py')
    console.transfer_file(
        archive_path, '/tmp/cosmos-deploy-plan.tar',
        'install -m600 /dev/null /tmp/cosmos-deploy-plan.tar',
    )
    result = console.run('''set -e
mkdir -p /tmp/cosmos-deploy-plan
tar -xf /tmp/cosmos-deploy-plan.tar -C /tmp/cosmos-deploy-plan
python3 /tmp/cosmos-deploy-plan/deploy-state.py plan /tmp/cosmos-deploy-plan/manifest.json
rm -rf /tmp/cosmos-deploy-plan /tmp/cosmos-deploy-plan.tar
''', timeout=120)
    return json.loads(result)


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
    config_home = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
    parser.add_argument('--user-config', type=Path, default=config_home / 'cosmos/nvim.lua')
    args = parser.parse_args()
    devices = discover_compatible_usb_ports()
    port = args.device
    if port is None and len(devices) == 1:
        port = devices[0]
    if port not in devices:
        raise SystemExit('Connect one Cosmo running Linux, or select it with make deploy DEVICE=/dev/ttyACM…')
    manifest, packages = create_manifest()
    with PhoneUsbConsole(port) as console:
        require_installation_shell(console)
        plan = read_deployment_plan(console, manifest)
        manifest['plan'] = plan
        if not (plan['changed'] or plan['deleted'] or plan['packages'] or plan['provision']):
            print('CosmOS already matches this build.')
            return
        print(
            f"Deploying {len(plan['changed'])} files, {len(plan['deleted'])} deletions, "
            f"{len(plan['packages'])} packages.", flush=True,
        )
        bundle = create_bundle(manifest, packages, args.user_config)
        prepare_network(console, port)
        target = '/tmp/cosmos-deploy.tar.gz'
        console.transfer_file(bundle, target, f'install -m 600 /dev/null {target}')
        console.run(f'''set -e
rm -rf /tmp/cosmos-deploy
mkdir -p /tmp/cosmos-deploy
tar -xzf {target} -C /tmp/cosmos-deploy
rm -f /run/cosmos-deploy.status
nohup setsid bash /tmp/cosmos-deploy/deploy-run.sh \\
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
