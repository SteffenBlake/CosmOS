#!/usr/bin/env python3
"""Plan and synchronize managed development files on the phone."""
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys

from package_files import file_identity

STATE = Path('/var/lib/cosmos/deploy.json')
MANAGED_DIRECTORIES = (
    'ansible', 'bin', 'LICENSES', 'stow', 'system/services', 'system/keyboard', 'system/udev', 'packaging/apt',
)
MANAGED_FILES = ('sources.lock.json', 'tools/log-output.py')


def repository_path():
    account = json.loads(Path('/etc/cosmos/account.json').read_text())
    return Path(pwd.getpwnam(account['username']).pw_dir) / 'CosmOS'


def managed_paths(repository):
    paths = set(MANAGED_FILES)
    for directory in MANAGED_DIRECTORIES:
        root = repository / directory
        if root.exists():
            paths.update(
                str(path.relative_to(repository)) for path in root.rglob('*')
                if not path.is_dir() and '__pycache__' not in path.parts
            )
    return paths


def validate_manifest(manifest):
    for name in manifest['files']:
        path = Path(name)
        if path.is_absolute() or '..' in path.parts:
            raise SystemExit(f'Invalid managed path: {name}')
        managed = name in MANAGED_FILES or any(name.startswith(directory + '/') for directory in MANAGED_DIRECTORIES)
        if not managed:
            raise SystemExit(f'Unmanaged deployment path: {name}')


def installed_package_matches(package, previous):
    result = subprocess.run(
        ['dpkg-query', '-W', '-f=${Status}\t${Version}', package['name']], capture_output=True, text=True,
    )
    expected = 'install ok installed\t' + package['version']
    return result.returncode == 0 and result.stdout == expected and previous == package['sha256']


def plan_deployment(manifest):
    validate_manifest(manifest)
    repository = repository_path()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    changed = [name for name, identity in manifest['files'].items() if file_identity(repository / name) != identity]
    deleted = sorted(name for name in managed_paths(repository) if name not in manifest['files'])
    packages = [
        package['filename'] for package in manifest['packages']
        if not installed_package_matches(package, state.get('packages', {}).get(package['name']))
    ]
    preferences = file_identity(repository.parent / '.config/cosmos/config.yaml')
    provision = state.get('files') != manifest['files'] or state.get('preferences') != preferences
    previous_files = state.get('files', {})
    session_paths = {
        name for name in set(previous_files) | set(manifest['files'])
        if name.startswith(('stow/', 'bin/cosmos-'))
    }
    restart = any(previous_files.get(name) != manifest['files'].get(name) for name in session_paths)
    restart = restart or state.get('preferences') != preferences
    return {
        'changed': changed, 'deleted': deleted, 'packages': packages,
        'provision': provision or bool(changed or deleted), 'restart': restart,
    }


def synchronize_files(bundle, manifest):
    repository = repository_path()
    plan = manifest['plan']
    for name in plan['deleted']:
        path = repository / name
        if path.is_file() or path.is_symlink():
            path.unlink()
    for name in plan['changed']:
        source = bundle / 'repository' / name
        destination = repository / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + '.cosmos-deploy')
        temporary.unlink(missing_ok=True)
        if source.is_symlink():
            temporary.symlink_to(os.readlink(source))
        else:
            shutil.copyfile(source, temporary)
            temporary.chmod(manifest['files'][name]['mode'])
        temporary.replace(destination)
    user = repository.parent.stat()
    for name in plan['changed']:
        path = repository / name
        os.chown(path, user.st_uid, user.st_gid, follow_symlinks=False)
        for parent in path.parents:
            if parent == repository.parent:
                break
            os.chown(parent, user.st_uid, user.st_gid)
    Path('/var/lib/cosmos/repository-pending').unlink(missing_ok=True)


def install_personal_config(bundle):
    repository = repository_path()
    personal = bundle / 'nvim-user.lua'
    destination = repository.parent / '.config/cosmos/nvim.lua'
    if not personal.is_file() or destination.exists():
        return
    user = repository.parent.stat()
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(personal, destination)
    destination.chmod(0o600)
    os.chown(destination, user.st_uid, user.st_gid)


def write_deployment_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temporary = STATE.with_suffix('.tmp')
    temporary.write_text(json.dumps(state))
    temporary.chmod(0o600)
    temporary.replace(STATE)


def package_hashes_by_name(packages):
    return {package['name']: package['sha256'] for package in packages}


def save_installed_packages(manifest):
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    state['packages'] = package_hashes_by_name(manifest['packages'])
    write_deployment_state(state)


def save_deployment(manifest):
    repository = repository_path()
    write_deployment_state({
        'files': manifest['files'],
        'packages': package_hashes_by_name(manifest['packages']),
        'preferences': file_identity(repository.parent / '.config/cosmos/config.yaml'),
    })


def main():
    action = sys.argv[1]
    if action == 'plan':
        print(json.dumps(plan_deployment(json.loads(Path(sys.argv[2]).read_text()))))
        return
    bundle = Path(sys.argv[2])
    manifest = json.loads((bundle / 'manifest.json').read_text())
    validate_manifest(manifest)
    if action == 'sync':
        synchronize_files(bundle, manifest)
    elif action == 'personal-config':
        install_personal_config(bundle)
    elif action == 'save':
        save_deployment(manifest)
    elif action == 'packages':
        save_installed_packages(manifest)
    else:
        raise SystemExit(f'Unknown deployment action: {action}')


if __name__ == '__main__':
    main()
