#!/usr/bin/python3
"""Compare installed packages with locally cached repository candidates."""
from ansible.module_utils.basic import AnsibleModule


def package_requirement(cache, name):
    if name not in cache:
        return True, name
    package = cache[name]
    expected = name
    if package.candidate:
        expected += '=' + package.candidate.version
    if package.installed is None:
        return True, expected
    version_differs = package.candidate and package.installed.version != package.candidate.version
    return bool(version_differs), expected


def read_package_requirements(names):
    import apt
    cache = apt.Cache()
    needed = []
    versions = {}
    for name in names:
        requires_installation, versions[name] = package_requirement(cache, name)
        if requires_installation:
            needed.append(name)
    return needed, versions


def main():
    module = AnsibleModule(
        argument_spec={
            'names': {'type': 'list', 'elements': 'str', 'required': True},
        },
        supports_check_mode=True,
    )
    try:
        needed, versions = read_package_requirements(module.params['names'])
    except Exception as error:
        module.fail_json(msg=f'Cannot read local package versions: {error}')
    module.exit_json(changed=False, needed=needed, versions=versions)


if __name__ == '__main__':
    main()
