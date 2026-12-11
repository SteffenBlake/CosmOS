#!/usr/bin/env python3
"""Prepare private image account settings with a salted password hash."""
import json
import os
from pathlib import Path
import re
import subprocess


def validate_account_credentials(username, password):
    if not re.fullmatch(r'[a-z][a-z0-9_-]{0,30}', username) or username == 'root':
        raise SystemExit('Use a non-root username starting with a letter (maximum 31 characters).')
    if not password or any(character in password for character in '\n\r\x00'):
        raise SystemExit('The administrator password must be a nonempty single line.')


def hash_account_password(password, previous_hash):
    command = ['openssl', 'passwd', '-6', '-stdin']
    if previous_hash.startswith('$6$'):
        command.extend(['-salt', previous_hash.split('$')[2]])
    password_hash = subprocess.check_output(command, input=password + '\n', text=True).strip()
    return password_hash


def configure_account(username, password):
    validate_account_credentials(username, password)
    path = Path('.artifacts/image-account.json')
    existing = json.loads(path.read_text()) if path.exists() else {}
    password_hash = hash_account_password(password, existing.get('password_hash', ''))
    account = {'username': username, 'password_hash': password_hash, 'default_password': password == 'cosmos'}
    if account != existing:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.touch(mode=0o600, exist_ok=True)
        temporary.chmod(0o600)
        temporary.write_text(json.dumps(account, indent=2) + '\n')
        temporary.replace(path)
    return account


def main():
    password_file = os.environ.get('PASSWORD_FILE', '')
    password = Path(password_file).read_text().rstrip('\n') if password_file else 'cosmos'
    configure_account(os.environ.get('COSMOS_USERNAME', 'cosmos'), password)


if __name__ == '__main__':
    main()
