#!/usr/bin/env python3
"""Read CosmOS apply, first-boot, and service logs over USB."""
import argparse
import shlex

from usb_console import connect_console, positive_integer


def build_log_command(source, lines, services):
    commands = ['set -e']
    if source in ('all', 'apply'):
        commands.append(
            f'''
printf '\\nApply log\\n'
if [ -f /var/log/cosmos/apply.log ]; then
    tail -n {lines} /var/log/cosmos/apply.log
else
    printf 'Apply log unavailable.\\n'
fi
'''
        )
    if source in ('all', 'first-boot'):
        commands.append(
            f'''
printf '\\nFirst-boot log\\n'
source /etc/cosmos/account.env
log_file="$COSMOS_HOME/.local/state/cosmos/first-boot.log"
if [ -f "$log_file" ]; then
    tail -n {lines} "$log_file"
else
    printf 'First-boot log unavailable.\\n'
fi
'''
        )
    if source in ('all', 'services'):
        commands.append("printf '\\nService errors this boot\\n'")
        commands.append(f'journalctl --boot --no-pager --priority=err --lines={lines}')
    if services:
        commands.append("printf '\\nSelected services this boot\\n'")
        unit_options = ' '.join('--unit=' + shlex.quote(unit) for unit in services)
        commands.append(f'journalctl --boot --no-pager --lines={lines} {unit_options}')
    return '\n'.join(commands)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', choices=['all', 'apply', 'first-boot', 'services'], default='all')
    parser.add_argument('--lines', type=positive_integer, default=50, help='Lines per log')
    parser.add_argument('--unit', action='append', default=[], help='Include a service journal; repeat for more')
    parser.add_argument('--device', help='USB serial port')
    parser.add_argument('--timeout', type=positive_integer, default=30, help='Response timeout in seconds')
    args = parser.parse_args()
    with connect_console(args.device) as console:
        print(console.run(build_log_command(args.source, args.lines, args.unit), timeout=args.timeout))


if __name__ == '__main__':
    main()
