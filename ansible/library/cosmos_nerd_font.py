#!/usr/bin/python3
"""Install a selected Nerd Font Mono release with its upstream checksum."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import Request, urlopen
import zipfile

from ansible.module_utils.basic import AnsibleModule


API = 'https://api.github.com/repos/ryanoasis/nerd-fonts/releases/tags/'


def download(url):
    request = Request(url, headers={'User-Agent': 'CosmOS'})
    with urlopen(request, timeout=60) as response:
        return response.read()


def fetch_release_checksum(asset, version):
    release = json.loads(download(API + version))
    archive = next(item for item in release['assets'] if item['name'] == asset + '.zip')
    digest = archive.get('digest', '')
    if digest and digest.startswith('sha256:'):
        return digest.removeprefix('sha256:')
    checksum_asset = next(item for item in release['assets'] if item['name'] == 'SHA-256.txt')
    for line in download(checksum_asset['browser_download_url']).decode().splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[1].lstrip('*./') == asset + '.zip':
            return fields[0]
    raise ValueError('The upstream release has no checksum for the selected font.')


def unpack_font(archive_path, destination):
    with zipfile.ZipFile(archive_path) as archive:
        for name in archive.namelist():
            filename = Path(name).name
            is_font = 'NerdFontMono-' in filename and filename.endswith(('.ttf', '.otf'))
            is_license = filename.upper().startswith(('LICENSE', 'OFL', 'COPYING'))
            if is_font or is_license:
                (destination / filename).write_bytes(archive.read(name))
    fonts = sorted(destination.glob('*NerdFontMono-*'))
    if not fonts:
        raise ValueError('The selected archive contains no Nerd Font Mono faces.')
    regular = next((font for font in fonts if 'Regular' in font.name), fonts[0])
    return regular


def install_font(home, asset, version, checksum):
    font_directory = home / '.local/share/fonts/cosmos' / asset
    font_directory.parent.mkdir(parents=True, exist_ok=True)
    url = f'https://github.com/ryanoasis/nerd-fonts/releases/download/{version}/{asset}.zip'
    archive_bytes = download(url)
    if hashlib.sha256(archive_bytes).hexdigest() != checksum:
        raise ValueError('The downloaded font differs from the upstream checksum.')
    with tempfile.TemporaryDirectory(dir=font_directory.parent) as temporary:
        stage = Path(temporary)
        archive = stage / 'font.zip'
        archive.write_bytes(archive_bytes)
        extracted = stage / 'faces'
        extracted.mkdir()
        regular_face = unpack_font(archive, extracted)
        family = subprocess.check_output(
            ['fc-scan', '--format', '%{family[0]}', str(regular_face)], text=True,
        ).strip()
        if font_directory.exists():
            shutil.rmtree(font_directory)
        extracted.rename(font_directory)
    subprocess.run(['fc-cache', '-f', str(font_directory)], check=True, capture_output=True)
    return family


def main():
    module = AnsibleModule(
        argument_spec={
            'home': {'type': 'path', 'required': True},
            'asset': {'type': 'str', 'required': True},
            'version': {'type': 'str', 'default': 'v3.5.1'},
            'checksum': {'type': 'str', 'default': ''},
        },
        supports_check_mode=True,
    )
    home = Path(module.params['home'])
    asset, version = module.params['asset'], module.params['version']
    if not re.fullmatch(r'[A-Za-z0-9_-]+', asset) or not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', version):
        module.fail_json(msg='Choose an upstream Nerd Font asset and release version.')
    marker = home / '.local/share/fonts/cosmos' / asset / 'release.json'
    installed = json.loads(marker.read_text()) if marker.is_file() else {}
    matches = installed.get('asset') == asset and installed.get('version') == version
    matches = matches and (not module.params['checksum'] or installed.get('checksum') == module.params['checksum'])
    if matches and list((home / '.local/share/fonts/cosmos' / asset).glob('*NerdFontMono-*')):
        module.exit_json(changed=False, **installed)
    if module.check_mode:
        module.exit_json(changed=True)
    try:
        checksum = module.params['checksum'] or fetch_release_checksum(asset, version)
        family = install_font(home, asset, version, checksum)
        installed = {'asset': asset, 'version': version, 'checksum': checksum, 'family': family}
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps(installed) + '\n')
        module.exit_json(changed=True, **installed)
    except (OSError, ValueError, StopIteration, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        module.fail_json(msg=f'Font installation failed: {error}')


if __name__ == '__main__':
    main()
