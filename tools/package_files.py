"""File hashing and deployment identity."""
import hashlib
import os


def calculate_file_sha256(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def file_identity(path):
    if path.is_symlink():
        return {'link': os.readlink(path)}
    if not path.is_file():
        return None
    return {'sha256': calculate_file_sha256(path), 'mode': path.stat().st_mode & 0o777}
