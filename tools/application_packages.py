#!/usr/bin/env python3
"""Package ARM64 applications from pinned sources and official releases."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from codex_release import read_codex_release_settings, stage_codex_release
from package_files import calculate_file_sha256
from packages import ROOT, build_deb, copy_file, write_package_manifest

APPLICATIONS = ('neovim', 'codex', 'discordo', 'lazydocker', 'ohmyzsh')


def read_git_output(source, *arguments):
    return subprocess.check_output(['git', '-C', str(source), *arguments], text=True).strip()


def calculate_source_fingerprint(source):
    digest = hashlib.sha256(read_git_output(source, 'rev-parse', 'HEAD').encode())
    filenames = subprocess.check_output(
        ['git', '-C', str(source), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
    )
    for filename in sorted(set(filenames.decode().split('\0')) - {''}):
        path = source / filename
        digest.update(filename.encode() + b'\0')
        if path.is_symlink():
            digest.update(os.readlink(path).encode())
        elif path.is_file():
            digest.update(bytes.fromhex(calculate_file_sha256(path)))
            digest.update(str(path.stat().st_mode).encode())
        else:
            digest.update(b'deleted')
    return digest.hexdigest()


def read_application_version(name, source):
    if name in ('discordo', 'ohmyzsh'):
        date = read_git_output(source, 'show', '-s', '--format=%cs', 'HEAD').replace('-', '')
        revision = read_git_output(source, 'rev-parse', '--short=12', 'HEAD')
        return f'0~git{date}.{revision}-1'
    tag = read_git_output(source, 'describe', '--tags', '--exact-match', 'HEAD')
    prefix = 'rust-v' if name == 'codex' else 'v'
    if not tag.startswith(prefix):
        raise SystemExit(f'Unexpected {name} release tag: {tag}')
    version = tag.removeprefix(prefix)
    if name != 'codex':
        return version + '-1'
    release = read_codex_release_settings()
    if version != release['version']:
        raise SystemExit('Codex source checkout and pinned release version differ.')
    return f"{version}-{release['package_revision']}"


def calculate_build_identity(name, source):
    recipes = (
        'tools/application_packages.py', 'tools/packages.py', 'tools/package_files.py',
        'tools/build/Dockerfile.applications', 'tools/build/packages-applications',
        'tools/build/arm64-toolchain.cmake',
        'tools/codex_release.py' if name == 'codex' else f'tools/build/application-{name}',
    )
    identity = {
        'source': calculate_source_fingerprint(source),
        'recipes': {recipe: calculate_file_sha256(ROOT / recipe) for recipe in recipes},
        'builder': os.environ['COSMOS_APPLICATION_BUILDER'],
        'host': subprocess.check_output(['dpkg', '--print-architecture'], text=True).strip(),
    }
    if name == 'codex':
        identity['release'] = read_codex_release_settings()
    return identity


def cached_package_matches(state_path, identity, package):
    if not state_path.is_file() or not package.is_file():
        return False
    previous = json.loads(state_path.read_text())
    return previous['identity'] == identity and previous['sha256'] == calculate_file_sha256(package)


def stage_licenses(name, source, stage):
    license_name = next(
        filename for filename in ('LICENSE.txt', 'LICENSE', 'LICENSE.md') if (source / filename).is_file()
    )
    documentation = f'usr/share/doc/{name}'
    copy_file(source / license_name, stage, documentation + '/copyright')
    if (source / 'NOTICE').is_file():
        copy_file(source / 'NOTICE', stage, documentation + '/NOTICE')


def stage_source_provenance(name, source, stage, fingerprint):
    provenance = stage / f'usr/share/doc/{name}/source.json'
    origin = {
        'repository': read_git_output(source, 'remote', 'get-url', 'origin'),
        'commit': read_git_output(source, 'rev-parse', 'HEAD'),
        'fingerprint': fingerprint,
    }
    if name == 'codex':
        origin['release'] = read_codex_release_settings()
    provenance.write_text(json.dumps(origin, indent=2) + '\n')


def is_elf_binary(path):
    with path.open('rb') as binary:
        return binary.read(4) == b'\x7fELF'


def require_arm64_elf(path):
    with path.open('rb') as binary:
        header = binary.read(20)
    byte_order = 'little' if header[5] == 1 else 'big'
    if int.from_bytes(header[18:20], byte_order) != 183:
        raise SystemExit(f'Expected an ARM64 binary in the package: {path}')


@contextmanager
def temporary_dependency_metadata(stage, package_name):
    debian = stage / 'debian'
    package_metadata = stage / 'DEBIAN'
    debian.mkdir()
    package_metadata.mkdir()
    (debian / 'control').write_text(
        'Source: cosmos-application\nSection: utils\nPriority: optional\n'
        f'Maintainer: CosmOS maintainers\n\nPackage: {package_name}\n'
        'Architecture: arm64\nDescription: CosmOS application\n',
    )
    try:
        yield
    finally:
        shutil.rmtree(debian)
        package_metadata.rmdir()


def write_bundled_library_metadata(stage, package_name):
    """Map bundled shared libraries to their owning Debian package."""
    library_directories = set()
    dependencies = set()
    for library in stage.rglob('*.so*'):
        if not library.is_file() or not is_elf_binary(library):
            continue
        library_directories.add(library.parent)
        dynamic_section = subprocess.check_output(['readelf', '-d', str(library)], text=True)
        soname = re.search(r'\(SONAME\).*\[(.+)\]', dynamic_section)
        if not soname:
            continue
        library_name, separator, abi_version = soname[1].partition('.so.')
        if separator:
            dependencies.add(f'{library_name} {abi_version} {package_name}')
    (stage / 'debian/shlibs.local').write_text(''.join(line + '\n' for line in sorted(dependencies)))
    return [f'-l{directory}' for directory in sorted(library_directories)]


def detect_binary_dependencies(stage, package_name):
    binaries = [
        str(path) for path in stage.rglob('*')
        if path.is_file() and not path.is_symlink() and is_elf_binary(path)
    ]
    if not binaries:
        return ''
    for binary in binaries:
        require_arm64_elf(Path(binary))
    binaries = [
        binary for binary in binaries
        if '(NEEDED)' in subprocess.check_output(['readelf', '-d', binary], text=True)
    ]
    if not binaries:
        return ''
    environment = os.environ.copy()
    environment['DEB_HOST_ARCH'] = 'arm64'
    bundled_library_paths = write_bundled_library_metadata(stage, package_name)
    output = subprocess.check_output(
        [
            'dpkg-shlibdeps', '-O', f'-x{package_name}', *bundled_library_paths,
            '-l/usr/lib/aarch64-linux-gnu', *['-e' + path for path in binaries],
        ],
        cwd=stage, text=True, env=environment,
    )
    return output.strip().removeprefix('shlibs:Depends=')


def build_application_package(name, output):
    source = ROOT / 'upstream' / name
    if not (source / '.git').exists():
        raise SystemExit(f'Initialize application sources: git submodule update --init upstream/{name}')
    version = read_application_version(name, source)
    identity = calculate_build_identity(name, source)
    package = output / f'{name}_{version}_arm64.deb'
    build_directory = ROOT / 'build/applications' / (identity['host'] + '-arm64') / name
    state_path = build_directory / 'package.json'
    if cached_package_matches(state_path, identity, package):
        print(f'{name}: source and package unchanged.', flush=True)
        return package
    prepare_build_directory(build_directory, identity['source'])
    environment = os.environ.copy()
    environment['SOURCE_DATE_EPOCH'] = read_git_output(source, 'show', '-s', '--format=%ct', 'HEAD')
    with tempfile.TemporaryDirectory(prefix='stage-', dir=build_directory) as temporary:
        stage = Path(temporary)
        if name == 'codex':
            stage_codex_release(stage)
        else:
            subprocess.run(
                ['bash', str(ROOT / f'tools/build/application-{name}'), str(build_directory), str(stage)],
                env=environment, check=True,
            )
        if calculate_source_fingerprint(source) != identity['source']:
            raise SystemExit(f'{name} source changed during packaging; rerun the build.')
        stage_licenses(name, source, stage)
        stage_source_provenance(name, source, stage, identity['source'])
        with temporary_dependency_metadata(stage, name):
            dependencies = detect_binary_dependencies(stage, name)
        extra_dependencies = {'codex': 'ca-certificates', 'ohmyzsh': 'zsh', 'lazydocker': 'docker-cli'}
        dependencies = ', '.join(filter(None, (dependencies, extra_dependencies.get(name, ''))))
        description = f'{name} built from upstream source'
        if name == 'codex':
            description = 'Codex CLI official upstream release'
        package = build_deb(stage, output, name, version, description, dependencies)
    state_path.write_text(json.dumps({'identity': identity, 'sha256': calculate_file_sha256(package)}) + '\n')
    return package


def prepare_build_directory(directory, fingerprint):
    marker = directory / 'source'
    if directory.exists() and (not marker.is_file() or marker.read_text().strip() != fingerprint):
        shutil.rmtree(directory)
    directory.mkdir(parents=True, exist_ok=True)
    marker.write_text(fingerprint + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application', choices=APPLICATIONS)
    arguments = parser.parse_args()
    applications = (arguments.application,) if arguments.application else APPLICATIONS
    output = ROOT / 'out/packages'
    packages = [build_application_package(name, output) for name in applications]
    manifest = f'application-{arguments.application}' if arguments.application else 'application'
    write_package_manifest(manifest, packages)
    keep = set(packages)
    for name in applications:
        for package in output.glob(f'{name}_*_arm64.deb'):
            if package not in keep:
                package.unlink()


if __name__ == '__main__':
    main()
