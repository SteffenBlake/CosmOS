"""Stage the pinned official Codex ARM64 runtime bundle."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen

from package_files import calculate_file_sha256
from packages import ROOT


def read_codex_release_settings():
    return json.loads((ROOT / 'sources.lock.json').read_text())['codex']


def download_release_archive(settings):
    filename = Path(urlparse(settings['url']).path).name
    cache = ROOT / '.artifacts/downloads'
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / f"rust-v{settings['version']}-{filename}"
    if archive.is_file() and calculate_file_sha256(archive) == settings['sha256']:
        return archive
    print(f"Downloading official Codex {settings['version']} ARM64 package.", flush=True)
    with tempfile.TemporaryDirectory(prefix='codex-', dir=cache) as temporary:
        download = Path(temporary) / filename
        with urlopen(settings['url'], timeout=120) as response, download.open('wb') as destination:
            shutil.copyfileobj(response, destination)
        if calculate_file_sha256(download) != settings['sha256']:
            raise SystemExit('Codex release archive SHA-256 differs from sources.lock.json.')
        download.replace(archive)
    return archive


def stage_codex_release(stage):
    settings = read_codex_release_settings()
    archive = download_release_archive(settings)
    runtime = stage / 'usr/lib/codex'
    runtime.mkdir(parents=True)
    subprocess.run(
        ['tar', '--zstd', '--no-same-owner', '-xf', str(archive), '-C', str(runtime)],
        check=True,
    )
    executables = stage / 'usr/bin'
    executables.mkdir(parents=True)
    (executables / 'codex').symlink_to('../lib/codex/bin/codex')
