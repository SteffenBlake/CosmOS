#!/usr/bin/python3
"""Update selected INI settings while retaining surrounding user configuration."""
from pathlib import Path
import re
import tempfile

from ansible.module_utils.basic import AnsibleModule


def update_section(lines, section, settings):
    header = '[' + section + ']'
    start = next((index for index, line in enumerate(lines) if line.strip() == header), None)
    if start is None:
        lines.extend(['\n', header + '\n'])
        start = len(lines) - 1
    end = next(
        (index for index in range(start + 1, len(lines)) if re.match(r'^\s*\[.*\]\s*$', lines[index])),
        len(lines),
    )
    updated = dict(settings)
    for index in range(start + 1, end):
        key = lines[index].split('=', 1)[0].strip()
        if '=' in lines[index] and key in updated:
            lines[index] = f'{key} = {updated.pop(key)}\n'
    lines[end:end] = [f'{key} = {value}\n' for key, value in updated.items()]


def main():
    module = AnsibleModule(
        argument_spec={'path': {'type': 'path', 'required': True}, 'sections': {'type': 'dict', 'required': True}},
        supports_check_mode=True,
    )
    path = Path(module.params['path'])
    original = path.read_text() if path.is_file() else ''
    lines = original.splitlines(keepends=True)
    if lines and not lines[-1].endswith('\n'):
        lines[-1] += '\n'
    for section, settings in module.params['sections'].items():
        update_section(lines, section, settings)
    updated = ''.join(lines)
    changed = original != updated
    if changed and not module.check_mode:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as temporary:
            temporary.write(updated)
        module.atomic_move(temporary.name, str(path))
    module.exit_json(changed=changed)


if __name__ == '__main__':
    main()
