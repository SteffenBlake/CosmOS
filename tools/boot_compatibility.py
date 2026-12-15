#!/usr/bin/env python3
"""Compare the built device tree with Android's overlay and bootloader memory reservations."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile


class DeviceTree:
    def __init__(self, path):
        self.path = path

    def read_property(self, node, name, value_type='x'):
        result = subprocess.run(
            ['fdtget', '-t', value_type, str(self.path), node, name],
            capture_output=True, text=True,
        )
        return result.stdout.strip() if result.returncode == 0 else None

    def children(self, node):
        result = subprocess.run(['fdtget', '-l', str(self.path), node], capture_output=True, text=True)
        return result.stdout.split() if result.returncode == 0 else []

    def cell_count(self, node, property_name, default):
        value = self.read_property(node, property_name)
        return int(value, 16) if value else default

    def memory_regions(self):
        address_cells = self.cell_count('/reserved-memory', '#address-cells', 2)
        size_cells = self.cell_count('/reserved-memory', '#size-cells', 2)
        regions = []
        for child in self.children('/reserved-memory'):
            property_text = self.read_property('/reserved-memory/' + child, 'reg')
            if property_text is None:
                continue
            regions.extend(decode_regions(child, property_text, address_cells, size_cells))
        return regions


def decode_regions(name, property_text, address_cells, size_cells):
    cells = [int(value, 16) for value in property_text.split()]
    stride = address_cells + size_cells
    if stride == 0 or len(cells) % stride:
        raise ValueError(f'Invalid reserved-memory reg property: {name}')
    regions = []
    for offset in range(0, len(cells), stride):
        address = combine_cells(cells[offset:offset + address_cells])
        size = combine_cells(cells[offset + address_cells:offset + stride])
        regions.append((name, address, address + size))
    return regions


def combine_cells(cells):
    value = 0
    for cell in cells:
        value = (value << 32) | cell
    return value


def extract_overlay(source, destination):
    image = source.read_bytes()
    if image[:4] == b'\xd0\x0d\xfe\xed':
        destination.write_bytes(image)
        return
    if len(image) < 32 or image[:4] != b'\xd7\xb7\xab\x1e':
        raise ValueError('Android overlay is neither a DTB nor a DTBO table.')
    entry_count, entries_offset = struct.unpack_from('>II', image, 16)
    if not entry_count or entries_offset + 8 > len(image):
        raise ValueError('Android overlay table has no readable first entry.')
    overlay_size, overlay_offset = struct.unpack_from('>II', image, entries_offset)
    if overlay_offset + overlay_size > len(image):
        raise ValueError('Android overlay entry extends beyond its image.')
    destination.write_bytes(image[overlay_offset:overlay_offset + overlay_size])


def compare_memory_regions(built_tree, android_tree):
    reservations = [region for region in android_tree.memory_regions() if region[0].startswith('mblock-')]
    if not reservations:
        return [('Android bootloader memory reservations available', False)]
    results = []
    for name, start, end in built_tree.memory_regions():
        collisions = [
            label for label, other_start, other_end in reservations
            if start < other_end and other_start < end
        ]
        description = f'{name}: {start:#x}–{end:#x}'
        if collisions:
            description += '; overlaps ' + ', '.join(collisions)
        results.append((description, not collisions))
    return results


def compare_trees(built_tree, android_tree):
    root_children = built_tree.children('/')
    decompiled = subprocess.check_output(['dtc', '-q', '-I', 'dtb', '-O', 'dts', str(built_tree.path)], text=True)
    results = [
        ('Merged device tree fits the bootloader’s 512 KiB buffer', built_tree.path.stat().st_size <= 512 * 1024),
        ('Boot arguments present', built_tree.read_property('/chosen', 'bootargs', 's') is not None),
        ('System memory node present', any(name == 'memory' or name.startswith('memory@') for name in root_children)),
        ('SCP description present', '"mediatek,scp"' in decompiled),
        ('Reserved memory node present', 'reserved-memory' in root_children),
        (
            'Bootloader display configuration present',
            built_tree.read_property('/odm/led@6', 'compatible', 's') is not None,
        ),
        (
            'Bootloader GPIO defaults present',
            built_tree.read_property('/gpio@10005000', 'gpio_init_default') is not None,
        ),
    ]
    return results + compare_memory_regions(built_tree, android_tree)


def compare_boot_configuration(base, overlay_image, live_tree):
    with tempfile.TemporaryDirectory(prefix='cosmos-compare-') as temporary:
        directory = Path(temporary)
        overlay = directory / 'overlay.dtb'
        merged = directory / 'merged.dtb'
        android = directory / 'android.dtb'
        extract_overlay(overlay_image, overlay)
        result = subprocess.run(
            ['fdtoverlay', '-i', str(base), '-o', str(merged), str(overlay)],
            capture_output=True, text=True,
        )
        if result.returncode:
            print('FAIL: Android overlay application: ' + result.stderr.strip())
            return False
        subprocess.run(
            [
                'dtc', '-q', '-I', 'dts' if live_tree.suffix == '.dts' else 'dtb', '-O', 'dtb',
                '-o', str(android), str(live_tree),
            ],
            check=True,
        )
        results = [('Android overlay applies', True)] + compare_trees(DeviceTree(merged), DeviceTree(android))
        for description, passed in results:
            print(f'{"PASS" if passed else "FAIL"}: {description}')
        return all(passed for _, passed in results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('overlay', type=Path)
    parser.add_argument('android_tree', type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if compare_boot_configuration(args.base, args.overlay, args.android_tree) else 1)


if __name__ == '__main__':
    main()
