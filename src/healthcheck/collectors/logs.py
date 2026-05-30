"""System log and error collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class LogsCollector(Collector):
    name = "logs"
    category = "Logs"
    title = "System Logs & Errors"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "High-priority journal entries (this boot)",
                        "journalctl -p err -b --no-pager 2>/dev/null | tail -n 30 "
                        "|| echo 'journalctl unavailable'"),
            self._check(executor, "Kernel ring buffer errors",
                        "dmesg --level=err,warn 2>/dev/null | tail -n 25 "
                        "|| echo 'dmesg not accessible (root may be required)'"),
            self._check(executor, "Recent OOM-killer events",
                        "dmesg 2>/dev/null | grep -i 'killed process' | tail -n 10 "
                        "|| echo 'no OOM events / not accessible'"),
            self._check(executor, "Largest log files under /var/log",
                        "du -ah /var/log 2>/dev/null | sort -rh | head -n 10", timeout=60),
            self._check(executor, "Journal disk usage",
                        "journalctl --disk-usage 2>/dev/null || echo 'journalctl unavailable'"),
            self._check(executor, "Failed login attempt count (auth log)",
                        "grep -ci 'failed password' /var/log/auth.log 2>/dev/null "
                        "|| journalctl -u ssh 2>/dev/null | grep -ci 'failed password' "
                        "|| echo 'log not accessible'"),
        ]
        return r
