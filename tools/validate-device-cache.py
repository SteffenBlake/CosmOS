#!/usr/bin/env python3
"""Require saved Cosmo boot metadata before an offline image build."""
from linux_device import validate_cached_boot_data


if __name__ == '__main__':
    validate_cached_boot_data()
