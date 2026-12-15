#!/usr/bin/env python3
"""Build a Cosmo Android-format boot image from a matched kernel, DTB, and initramfs."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


def build_boot_image(kernel, device_tree, initramfs, output, mkbootimg):
    if initramfs.stat().st_size > 16 * 1048576:
        raise SystemExit('Initramfs exceeds the Cosmo bootloader limit of 16 MiB.')
    with tempfile.TemporaryDirectory(prefix='cosmos-boot-') as directory:
        combined_kernel = Path(directory) / 'Image.gz-dtb'
        combined_kernel.write_bytes(kernel.read_bytes() + device_tree.read_bytes())
        subprocess.run(
            [
                sys.executable, str(mkbootimg),
                '--header_version', '1', '--kernel', str(combined_kernel), '--ramdisk', str(initramfs),
                '--base', '0x40078000', '--kernel_offset', '0x00008000', '--ramdisk_offset', '0x14f88000',
                '--second_offset', '0x00e88000', '--tags_offset', '0x13f88000', '--pagesize', '2048',
                '--os_version', '9.0.0', '--os_patch_level', '2020-04',
                '--cmdline',
                'bootopt=64S3,32N2,64N2 console=ttyGS0,115200 console=tty0 '
                'fbcon=rotate:3,font:COSMOS24x48,padding:1 slub_debug=- panic=10 '
                'loglevel=4 regulator_ignore_unused vt.global_cursor_default=0',
                '--output', str(output),
            ],
            check=True,
        )
    if output.stat().st_size > 32 * 1048576:
        output.unlink()
        raise SystemExit('Boot image exceeds the Cosmo boot slot limit of 32 MiB.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('kernel', 'dtb', 'initramfs', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--mkbootimg', type=Path, default=Path(__file__).with_name('mkbootimg.py'))
    args = parser.parse_args()
    build_boot_image(args.kernel, args.dtb, args.initramfs, args.output, args.mkbootimg)


if __name__ == '__main__':
    main()
