#!/usr/bin/python3
"""Install managed session commands and remove commands withdrawn from provisioning."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from ansible.module_utils.basic import AnsibleModule


def files_match(source, destination):
    if destination.is_symlink() or not destination.is_file():
        return False
    if destination.stat().st_mode & 0o777 != 0o755:
        return False
    with source.open('rb') as original, destination.open('rb') as installed:
        return hashlib.file_digest(original, 'sha256').digest() == hashlib.file_digest(installed, 'sha256').digest()


def install_command(module, source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        shutil.copyfile(source, temporary_path)
        temporary_path.chmod(0o755)
        module.atomic_move(str(temporary_path), str(destination))
    finally:
        temporary_path.unlink(missing_ok=True)


def synchronize_commands(module):
    source_directory = Path(module.params['source_directory'])
    commands = module.params['destinations']
    state_path = Path('/var/lib/cosmos/session-commands.json')
    previous = json.loads(state_path.read_text()) if state_path.exists() else []
    destinations = list(commands.values())
    removed = [Path(name) for name in previous if name not in destinations]
    changed = [
        name for name, destination in commands.items()
        if not files_match(source_directory / name, Path(destination))
    ]
    state_changed = previous != destinations
    if module.check_mode:
        return bool(changed or removed or state_changed)
    for path in removed:
        path.unlink(missing_ok=True)
    for name in changed:
        install_command(module, source_directory / name, Path(commands[name]))
    if state_changed:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = state_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(destinations))
        temporary.chmod(0o600)
        temporary.replace(state_path)
    return bool(changed or removed or state_changed)


def main():
    module = AnsibleModule(
        argument_spec={
            'source_directory': {'type': 'path', 'required': True},
            'destinations': {'type': 'dict', 'required': True},
        },
        supports_check_mode=True,
    )
    try:
        module.exit_json(changed=synchronize_commands(module))
    except OSError as error:
        module.fail_json(msg=str(error))


if __name__ == '__main__':
    main()
