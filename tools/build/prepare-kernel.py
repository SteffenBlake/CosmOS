#!/usr/bin/env python3
"""Apply the pinned PennyOS base and CosmOS display configuration."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path('/work')
KERNEL_CHECKOUT = ROOT / 'build/linux'
UPSTREAM = ROOT / 'upstream/pennyos'


def write_if_changed(path, content):
    if not path.exists() or path.read_bytes() != content:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def copy_if_changed(source, destination):
    write_if_changed(destination, source.read_bytes())


def kernel_git(*args):
    command = ['git', '-c', f'safe.directory={KERNEL_CHECKOUT}', '-C', str(KERNEL_CHECKOUT), *args]
    return subprocess.run(command, check=True, capture_output=True).stdout


def collect_patches():
    directories = [UPSTREAM / 'devicetree', UPSTREAM / 'kernel/patches', ROOT / 'hardware']
    return [patch for directory in directories for patch in sorted(directory.glob('*.patch'))]


def prepare_checkout(lock):
    if not (KERNEL_CHECKOUT / '.git').exists():
        KERNEL_CHECKOUT.mkdir(parents=True, exist_ok=True)
        subprocess.run(['git', 'init', '--object-format=sha1', str(KERNEL_CHECKOUT)], check=True)
        kernel_git('remote', 'add', 'origin', lock['kernel']['url'])
        kernel_git('fetch', '--depth=1', 'origin', lock['kernel']['commit'])
        kernel_git('checkout', '--detach', 'FETCH_HEAD')
    if kernel_git('rev-parse', 'HEAD').decode().strip() != lock['kernel']['commit']:
        raise SystemExit('Kernel checkout does not match sources.lock.json; refusing to reset a source tree.')
    upstream_revision = subprocess.check_output(
        [
            'git', '-c', f'safe.directory={UPSTREAM}', '-C', str(UPSTREAM), 'rev-parse', 'HEAD',
        ]
    ).decode().strip()
    if upstream_revision != lock['pennyos']:
        raise SystemExit('PennyOS revision differs from sources.lock.json')


def normalize_patch_content(content):
    return content.rstrip() if content is not None else None


def reconcile_patch_file(stage, name, original):
    target = KERNEL_CHECKOUT / name
    current = target.read_bytes() if target.exists() else None
    expected = (stage / name).read_bytes() if (stage / name).exists() else None
    comparable = current
    if name.endswith('/mt6771-planet-cosmocom.dts') and comparable is not None:
        include_pattern = (
            rb'^#include "(?:cosmos-[a-z0-9-]+|pennyos-[a-z0-9-]+'
            rb'|mt6771-mtk-lk-compat)\.dtsi"\n?'
        )
        comparable = re.sub(include_pattern, b'', comparable, flags=re.M)
    accepted_contents = (normalize_patch_content(original), normalize_patch_content(expected))
    if normalize_patch_content(comparable) not in accepted_contents:
        raise SystemExit(f'Unexpected local kernel edits in {name}; refusing to overwrite them.')
    if normalize_patch_content(comparable) == normalize_patch_content(expected):
        return
    if expected is None:
        target.unlink(missing_ok=True)
        return
    write_if_changed(target, expected)


def stage_base_file(stage, name):
    blob = subprocess.run(['git', '-C', str(KERNEL_CHECKOUT), 'show', f'HEAD:{name}'], capture_output=True)
    if blob.returncode != 0:
        return None
    write_if_changed(stage / name, blob.stdout)
    return blob.stdout


def apply_patch_series():
    patches = collect_patches()
    # Stage the full series from pinned base files; accept only base or fully patched build-tree content.
    paths = set()
    for patch in patches:
        for old, new in re.findall(r'^diff --git a/(\S+) b/(\S+)$', patch.read_text(), re.M):
            if old != new:
                raise SystemExit('Renamed files in the patch series need explicit handling')
            paths.add(old)
    with tempfile.TemporaryDirectory(prefix='cosmos-kernel-patches-') as temporary:
        stage = Path(temporary)
        subprocess.run(['git', 'init', '-q', str(stage)], check=True)
        original = {}
        for name in paths:
            original[name] = stage_base_file(stage, name)
        for patch in patches:
            subprocess.run(['git', '-C', str(stage), 'apply', str(patch)], check=True)
        for name in sorted(paths):
            reconcile_patch_file(stage, name, original[name])


def install_panel_driver():
    panel = KERNEL_CHECKOUT / 'drivers/gpu/drm/panel'
    copy_if_changed(ROOT / 'hardware/panel-planet-nt36672.c', panel / 'panel-planet-nt36672.c')
    copy_if_changed(ROOT / 'hardware/nt36672-init.h', panel / 'nt36672-init.h')
    for name, text in {
        'Makefile': '\nobj-$(CONFIG_DRM_PANEL_PLANET_NT36672) += panel-planet-nt36672.o\n',
        'Kconfig': (
            '\nconfig DRM_PANEL_PLANET_NT36672\n'
            '\ttristate "Planet Cosmo NT36672 candidate panel"\n'
            '\tdepends on OF && DRM_MIPI_DSI && BACKLIGHT_CLASS_DEVICE\n'
        ),
    }.items():
        panel_build_config = panel / name
        content = panel_build_config.read_text()
        has_panel_config = (
            'CONFIG_DRM_PANEL_PLANET_NT36672' in content
            or 'config DRM_PANEL_PLANET_NT36672' in content
        )
        if not has_panel_config:
            panel_build_config.write_text(content + text)


def configure_device_tree():
    device_tree_directory = KERNEL_CHECKOUT / 'arch/arm64/boot/dts/mediatek'
    includes = [
        'pennyos-power-key.dtsi', 'pennyos-lid-keys.dtsi', 'pennyos-kbd-backlight.dtsi',
        'pennyos-leds.dtsi', 'pennyos-consys.dtsi', 'mt6771-mtk-lk-compat.dtsi',
    ]
    for name in includes:
        copy_if_changed(UPSTREAM / 'devicetree' / name, device_tree_directory / name)
    copy_if_changed(ROOT / 'hardware/cosmos-nt36672.dtsi', device_tree_directory / 'cosmos-nt36672.dtsi')
    board = device_tree_directory / 'mt6771-planet-cosmocom.dts'
    text = board.read_text()
    for name in ['cosmos-nt36672.dtsi', *includes]:
        line = f'#include "{name}"'
        if line not in text:
            text += '\n' + line + '\n'
    write_if_changed(board, text.encode())


def main():
    lock = json.loads((ROOT / 'sources.lock.json').read_text())
    prepare_checkout(lock)
    apply_patch_series()
    install_panel_driver()
    configure_device_tree()


if __name__ == '__main__':
    main()
