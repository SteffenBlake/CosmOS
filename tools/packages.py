#!/usr/bin/env python3
"""Build CosmOS ARM64 kernel and configuration TUI Debian packages."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from package_files import calculate_file_sha256


ROOT = Path(__file__).resolve().parents[1]


def copy_file(source, stage, destination, mode=0o644):
    target = stage / destination.lstrip('/')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    target.chmod(mode)


def write_file(stage, destination, content, mode=0o644):
    target = stage / destination.lstrip('/')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    target.chmod(mode)


def build_deb(stage, output, name, version, description, dependencies=''):
    control = (
        f'Package: {name}\nVersion: {version}\nArchitecture: arm64\n'
        f'Maintainer: CosmOS maintainers\nSection: admin\nPriority: optional\n'
        f'Description: {description}\n'
    )
    if dependencies:
        control += f'Depends: {dependencies}\n'
    write_file(stage, 'DEBIAN/control', control)
    return build_archive(stage, output, name, version)


def build_archive(stage, output, name, version):
    stage.chmod(0o755)
    output.mkdir(parents=True, exist_ok=True)
    package = output / f'{name}_{version}_arm64.deb'
    environment = os.environ.copy()
    environment['SOURCE_DATE_EPOCH'] = '0'
    temporary = package.with_suffix('.deb.part')
    try:
        subprocess.run(
            ['dpkg-deb', '--root-owner-group', '-Zxz', '-z1', '--build', str(stage), str(temporary)],
            env=environment,
            check=True,
        )
        if not package.is_file() or calculate_file_sha256(temporary) != calculate_file_sha256(package):
            temporary.replace(package)
    finally:
        temporary.unlink(missing_ok=True)
    return package


def package_setup(output, version):
    with tempfile.TemporaryDirectory(prefix='cosmos-setup-') as temporary:
        stage = Path(temporary)
        copy_file(ROOT / 'out/wizard/cosmos-setup', stage, 'usr/libexec/cosmos-setup', 0o755)
        package = build_deb(
            stage, output, 'cosmos-setup', version, 'CosmOS configuration TUI',
            'libicu76, libssl3t64, ca-certificates',
        )
    write_package_manifest('setup', [package])


def stage_kernel_support(stage):
    for name in ('build-boot.py', 'install-boot.py'):
        copy_file(ROOT / 'packaging/kernel' / name, stage, 'usr/lib/cosmos/kernel/' + name, 0o755)
    copy_file(
        ROOT / 'upstream/mkbootimg/mkbootimg.py', stage, 'usr/lib/cosmos/kernel/mkbootimg.py',
    )
    copy_file(
        ROOT / 'upstream/mkbootimg/gki/generate_gki_certificate.py', stage,
        'usr/lib/cosmos/kernel/gki/generate_gki_certificate.py',
    )
    copy_file(
        ROOT / 'LICENSES/Apache-2.0', stage,
        'usr/share/doc/cosmos-kernel-support/mkbootimg.Apache-2.0',
    )
    copy_file(ROOT / 'packaging/kernel/zz-cosmos-boot', stage, 'etc/kernel/postinst.d/zz-cosmos-boot', 0o755)
    for name in ('cosmos-wifi-init', 'cosmos-radio-firmware'):
        copy_file(ROOT / 'bin' / name, stage, 'usr/libexec/' + name, 0o755)
    for name in ('cosmos-wmt.service', 'cosmos-wifi.service'):
        copy_file(ROOT / 'system/services' / name, stage, 'usr/lib/systemd/system/' + name)
    write_file(
        stage, 'DEBIAN/postinst',
        '#!/bin/sh\nset -eu\n'
        'if [ "$1" = configure ] && [ ! -e /etc/cosmos/image-build ]; then\n'
        '  systemctl daemon-reload\n  systemctl enable cosmos-wmt.service cosmos-wifi.service\nfi\n',
        0o755,
    )
    write_file(
        stage, 'DEBIAN/prerm',
        '#!/bin/sh\nset -eu\n'
        'if [ "$1" = remove ] && [ -d /run/systemd/system ]; then\n'
        '  systemctl disable --now cosmos-wifi.service cosmos-wmt.service\nfi\n',
        0o755,
    )
    write_file(
        stage, 'DEBIAN/postrm',
        '#!/bin/sh\nset -eu\n'
        'if [ -d /run/systemd/system ]; then\n  systemctl daemon-reload\nfi\n',
        0o755,
    )


def stage_kernel_image(stage, release):
    copy_file(
        ROOT / 'upstream/linux/LICENSES/preferred/GPL-2.0', stage,
        f'usr/share/doc/linux-image-{release}/copyright',
    )
    copy_file(ROOT / 'out/kernel/Image.gz', stage, f'boot/vmlinuz-{release}')
    copy_file(
        ROOT / 'out/kernel/mt6771-planet-cosmocom.dtb', stage,
        f'boot/dtbs/{release}/mt6771-planet-cosmocom.dtb',
    )
    copy_file(ROOT / 'build/initramfs/ramdisk.gz', stage, f'boot/initrd.img-{release}')
    copy_file(ROOT / 'out/kernel/.config', stage, f'boot/config-{release}')
    copy_file(ROOT / 'out/kernel/System.map', stage, f'boot/System.map-{release}')
    modules = stage / 'lib/modules' / release
    shutil.copytree(ROOT / 'out/modules/lib/modules' / release, modules)
    copy_file(ROOT / 'out/radio/cosmos-wmtd', stage, f'usr/lib/cosmos/kernel/{release}/cosmos-wmtd', 0o755)
    copy_file(ROOT / 'LICENSE', stage, f'usr/share/doc/linux-image-{release}/cosmos-wmtd.MIT')
    copy_file(ROOT / 'src/Radio/PROTOCOL.json', stage, f'usr/share/doc/linux-image-{release}/cosmos-wmtd-protocol.json')
    copy_file(ROOT / 'out/radio/release', stage, f'usr/lib/cosmos/kernel/{release}/radio-release')
    subprocess.run(['depmod', '-b', str(stage), release], check=True)
    postinst = (
        '#!/bin/sh\nset -eu\n'
        f'if [ "$1" = configure ]; then\n  depmod -a "{release}"\n'
        f'  run-parts --arg="{release}" --arg="/boot/vmlinuz-{release}" /etc/kernel/postinst.d\n'
        '  if [ ! -e /etc/cosmos/image-build ]; then touch /run/reboot-required; fi\nfi\n'
    )
    write_file(stage, 'DEBIAN/postinst', postinst, 0o755)
    write_file(
        stage, 'DEBIAN/prerm',
        '#!/bin/sh\nset -eu\n'
        f'if [ "$1" = remove ] && [ "$(uname -r)" = "{release}" ]; then\n'
        '  echo "Boot another kernel before removing the running kernel." >&2\n  exit 1\nfi\n',
        0o755,
    )
    write_file(
        stage, 'DEBIAN/postrm',
        f'#!/bin/sh\nset -eu\nif [ -d "/lib/modules/{release}" ]; then\n'
        f'  depmod -a "{release}"\nfi\n', 0o755,
    )


def package_kernel(output, version):
    release = (ROOT / 'out/kernel/release').read_text().strip()
    if (ROOT / 'out/radio/release').read_text().strip() != release:
        raise SystemExit('Kernel and radio releases differ; run make radio.')
    subprocess.run(['dpkg', '--validate-pkgname', 'linux-image-' + release], check=True)
    with tempfile.TemporaryDirectory(prefix='cosmos-kernel-package-') as temporary:
        directory = Path(temporary)
        support = directory / 'support'
        stage_kernel_support(support)
        support_package = build_deb(
            support, output, 'cosmos-kernel-support', version,
            'Cosmo bootloader integration for Debian kernel packages',
            'python3, kmod, debianutils, bash, util-linux, systemd',
        )
        image = directory / 'image'
        stage_kernel_image(image, release)
        image_name = 'linux-image-' + release
        image_package = build_deb(
            image, output, image_name, version, 'Linux kernel and matched Cosmo radio drivers',
            f'cosmos-kernel-support (>= {version}), kmod',
        )
        meta = directory / 'meta'
        meta_package = build_deb(
            meta, output, 'cosmos-kernel', version, 'Current CosmOS kernel', f'{image_name} (= {version})',
        )
    write_package_manifest('kernel', [support_package, image_package, meta_package])


def write_package_manifest(kind, packages):
    paths = [path.relative_to(ROOT) if path.is_relative_to(ROOT) else path for path in packages]
    manifest = ROOT / f'out/{kind}-packages.list'
    contents = ''.join(str(path) + '\n' for path in paths)
    if manifest.is_file() and manifest.read_text() == contents:
        manifest_timestamp = manifest.stat().st_mtime_ns
        if all(package.stat().st_mtime_ns <= manifest_timestamp for package in packages):
            return
    manifest.write_text(contents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['kernel', 'setup'])
    parser.add_argument('--version', default=os.environ.get('VERSION', 'dev'))
    parser.add_argument('--output', type=Path, default=ROOT / 'out/packages')
    args = parser.parse_args()
    version = '0~dev' if args.version == 'dev' else args.version.removeprefix('v')
    subprocess.run(['dpkg', '--validate-version', version], check=True)
    if args.kind == 'setup':
        package_setup(args.output.resolve(), version)
        return
    package_kernel(args.output.resolve(), version)


if __name__ == '__main__':
    main()
