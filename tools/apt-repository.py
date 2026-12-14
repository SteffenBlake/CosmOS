#!/usr/bin/env python3
"""Build and sign a static CosmOS APT repository."""
import argparse
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from package_files import calculate_file_sha256

ROOT = Path(__file__).resolve().parents[1]


def apt_archive(arguments, directory):
    executable = shutil.which('apt-ftparchive')
    command = [executable, *arguments] if executable else [
        'docker', 'run', '--rm', '--user', f'{os.getuid()}:{os.getgid()}',
        '-v', f'{directory}:/repository', '-w', '/repository',
        'cosmos-build', 'apt-ftparchive', *arguments,
    ]
    return subprocess.check_output(command, cwd=directory)


def copy_packages(sources, output):
    pool = output / 'pool/main'
    pool.mkdir(parents=True)
    for source_directory in sources:
        for source in source_packages(source_directory):
            copy_package(source, pool)
    if not list(pool.glob('*.deb')):
        raise SystemExit('Build packages before generating the APT repository.')


def source_packages(source):
    if source.is_file():
        return [ROOT / line for line in source.read_text().splitlines() if line]
    return sorted(source.rglob('*.deb'))


def copy_package(source, pool):
    architecture = subprocess.check_output(['dpkg-deb', '-f', str(source), 'Architecture'], text=True).strip()
    if architecture not in ('arm64', 'all'):
        raise SystemExit(f'Unsupported repository package architecture: {source}')
    target = pool / source.name
    if target.exists():
        if calculate_file_sha256(target) != calculate_file_sha256(source):
            raise SystemExit(f'Published package bytes changed for {source.name}; bump its version.')
        return
    shutil.copyfile(source, target)


def signing_fingerprint(signing_home):
    public_key = ROOT / 'packaging/apt/cosmos-archive-keyring.asc'
    details = subprocess.check_output(
        ['gpg', '--batch', '--with-colons', '--show-keys', str(public_key)], text=True,
    )
    fingerprint = next(line.split(':')[9] for line in details.splitlines() if line.startswith('fpr:'))
    subprocess.run(
        ['gpg', '--homedir', str(signing_home), '--batch', '--list-secret-keys', fingerprint],
        stdout=subprocess.DEVNULL,
        check=True,
    )
    return fingerprint


def write_indexes(output):
    distribution = output / 'dists/stable'
    architecture = distribution / 'main/binary-arm64'
    architecture.mkdir(parents=True)
    packages = apt_archive(['packages', 'pool'], output)
    (architecture / 'Packages').write_bytes(packages)
    (architecture / 'Packages.gz').write_bytes(gzip.compress(packages, mtime=0))
    release = apt_archive(
        [
            '-o', 'APT::FTPArchive::Release::Origin=CosmOS',
            '-o', 'APT::FTPArchive::Release::Label=CosmOS',
            '-o', 'APT::FTPArchive::Release::Suite=stable',
            '-o', 'APT::FTPArchive::Release::Codename=cosmos',
            '-o', 'APT::FTPArchive::Release::Architectures=arm64',
            '-o', 'APT::FTPArchive::Release::Components=main',
            'release', 'dists/stable',
        ],
        output,
    )
    (distribution / 'Release').write_bytes(release)
    return distribution


def sign_release(distribution, signing_home, fingerprint):
    command = ['gpg', '--homedir', str(signing_home), '--batch', '--yes', '--local-user', fingerprint]
    subprocess.run(
        [*command, '--clearsign', '--output', str(distribution / 'InRelease'), str(distribution / 'Release')],
        check=True,
    )
    subprocess.run(
        [
            *command, '--armor', '--detach-sign', '--output', str(distribution / 'Release.gpg'),
            str(distribution / 'Release'),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packages', type=Path, action='append', required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'out/apt')
    default_home = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share'))
    parser.add_argument('--signing-home', type=Path, default=default_home / 'cosmos/repository-signing')
    args = parser.parse_args()
    args.output = args.output.resolve()
    if args.output == ROOT or args.output in ROOT.parents:
        parser.error('Choose a dedicated repository output directory.')
    if args.output.exists() and any(args.output.iterdir()) and not (args.output / 'dists/stable/InRelease').is_file():
        parser.error('Output directory contains files outside a generated APT repository.')
    fingerprint = signing_fingerprint(args.signing_home)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cosmos-apt-', dir=args.output.parent) as temporary:
        output = Path(temporary).resolve()
        copy_packages(args.packages, output)
        distribution = write_indexes(output)
        sign_release(distribution, args.signing_home, fingerprint)
        for name in ('cosmos-archive-keyring.asc', 'index.html'):
            shutil.copyfile(ROOT / 'packaging/apt' / name, output / name)
        (output / '.nojekyll').touch()
        if args.output.exists():
            shutil.rmtree(args.output)
        shutil.copytree(output, args.output)
    print(f'Signed APT repository: {args.output}')


if __name__ == '__main__':
    main()
