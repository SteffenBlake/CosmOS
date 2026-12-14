#!/usr/bin/env python3
"""Wait up to ten minutes for this checkout's running Make jobs."""
from pathlib import Path
import time


def read_process(pid):
    try:
        fields = (Path('/proc') / str(pid) / 'stat').read_text().rpartition(') ')[2].split()
        return {'parent': int(fields[1]), 'started': fields[19], 'state': fields[0]}
    except (OSError, IndexError):
        return None


def has_make_ancestor(pid, make_pids):
    process = read_process(pid)
    while process and process['parent'] > 1:
        parent = process['parent']
        if parent in make_pids:
            return True
        process = read_process(parent)
    return False


def find_build_jobs(project):
    jobs = {}
    project_processes = set()
    for directory in Path('/proc').iterdir():
        if not directory.name.isdecimal():
            continue
        try:
            arguments = (directory / 'cmdline').read_bytes().decode(errors='replace').split('\0')
        except OSError:
            continue
        pid = int(directory.name)
        mount = str(project) + ':/work'
        if mount in arguments or mount + ':ro' in arguments:
            project_processes.add(pid)
        if Path(arguments[0]).name not in ('make', 'gmake'):
            continue
        targets = [
            argument for argument in arguments[1:]
            if argument and not argument.startswith('-') and '=' not in argument
        ]
        jobs[pid] = (' '.join(targets) or 'default', read_process(pid))
        if (directory / 'cwd').resolve() == project:
            project_processes.add(pid)
    project_jobs = {}
    for pid in project_processes:
        while pid > 1:
            process = read_process(pid)
            if process is None:
                break
            if pid in jobs:
                project_jobs[pid] = jobs[pid]
            pid = process['parent']
    return {pid: job for pid, job in project_jobs.items() if job[1] and not has_make_ancestor(pid, project_jobs)}


def wait_for_job(pid, original, deadline):
    while True:
        current = read_process(pid)
        if current is None or current['started'] != original['started'] or current['state'] == 'Z':
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(1, remaining))


def main():
    deadline = time.monotonic() + 600
    jobs = find_build_jobs(Path(__file__).resolve().parents[4])
    targets = dict.fromkeys(['build', 'packages-applications', *[job[0] for job in jobs.values()]])
    for target in targets:
        matching = [(pid, original) for pid, (name, original) in jobs.items() if name == target]
        if not matching:
            print(f'{target}: not found', flush=True)
        for pid, original in matching:
            if not wait_for_job(pid, original, deadline):
                print(f'{target}: pending (10-minute timeout while watching PID {pid})', flush=True)
                return 124
            print(f'{target}: finished (PID {pid}; exit code unavailable)', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
