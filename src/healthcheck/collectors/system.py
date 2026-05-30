"""System-wide information collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class SystemCollector(Collector):
    name = "system"
    category = "System Information"
    title = "System & Operating System"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Hostname", "hostname -f 2>/dev/null || hostname"),
            self._check(executor, "Kernel and architecture", "uname -a"),
            self._check(executor, "Distribution", "cat /etc/os-release 2>/dev/null"),
            self._check(executor, "Uptime", "uptime"),
            self._check(executor, "Date / time / timezone",
                        "timedatectl 2>/dev/null || date"),
            self._check(executor, "Last boot time", "who -b 2>/dev/null || uptime -s"),
            self._check(executor, "Virtualization detection",
                        "systemd-detect-virt 2>/dev/null || echo unknown"),
            self._check(executor, "Recent reboots", "last -x reboot 2>/dev/null | head -n 5"),
        ]
        return r
