"""Render provisioning tasks with Nerd Font status icons and elapsed times."""
import json
import os
import time

from ansible.plugins.callback import CallbackBase


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = 'stdout'
    CALLBACK_NAME = 'cosmos'

    # nf-cod-play U+EB2C, nf-cod-check U+EAB2, nf-cod-close U+EA76.
    icons = {'running': '\ueb2c', 'ok': '\ueab2', 'changed': '\ueab2', 'failed': '\uea76'}
    colors = {'running': '36', 'ok': '90', 'changed': '32', 'failed': '31'}

    def __init__(self):
        super().__init__()
        self.task_started = time.monotonic()
        self.play_started = self.task_started

    def emit(self, status, message):
        prefix = self.icons[status]
        if os.environ.get('NO_ICONS') == '1':
            prefix = status.upper()
        line = f'{prefix}  {message}'
        if os.environ.get('COSMOS_LOG_COLOR') == '1':
            line = f'\033[{self.colors[status]}m{line}\033[0m'
        self._display.display(line)

    def v2_playbook_on_play_start(self, play):
        self.play_started = time.monotonic()
        self.emit('running', play.get_name())

    def v2_playbook_on_task_start(self, task, is_conditional):
        self.task_started = time.monotonic()
        self.emit('running', task.get_name())

    def report_result(self, result, status):
        elapsed = time.monotonic() - self.task_started
        self.emit(status, f'{status.upper()}  {elapsed:.2f}s')
        if status == 'failed':
            self.show_failure(result)

    def show_failure(self, result):
        if result._task.no_log or result._result.get('_ansible_no_log'):
            self.emit('failed', 'Task output is private.')
            return
        details = {
            key: result._result[key]
            for key in ('msg', 'rc', 'stdout', 'stderr', 'exception')
            if result._result.get(key) is not None
        }
        self._display.display(json.dumps(details, ensure_ascii=False, indent=2))

    def v2_runner_on_ok(self, result):
        self.report_result(result, 'changed' if result._result.get('changed') else 'ok')

    def v2_runner_on_failed(self, result, ignore_errors=False):
        self.report_result(result, 'failed')

    def v2_runner_on_skipped(self, result):
        elapsed = time.monotonic() - self.task_started
        self.emit('ok', f'SKIPPED  {elapsed:.2f}s')

    def v2_runner_item_on_failed(self, result):
        self.report_result(result, 'failed')

    def v2_runner_on_unreachable(self, result):
        self.report_result(result, 'failed')

    def v2_playbook_on_stats(self, stats):
        elapsed = time.monotonic() - self.play_started
        for host in sorted(stats.processed):
            summary = stats.summarize(host)
            status = 'failed' if summary['failures'] or summary['unreachable'] else 'ok'
            self.emit(
                status,
                f"{host}  {summary['ok']} completed · {summary['changed']} changed · "
                f"{summary['failures']} failed · {summary['unreachable']} unreachable · {elapsed:.1f}s",
            )
