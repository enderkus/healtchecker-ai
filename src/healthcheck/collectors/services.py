"""Service and scheduled-task collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class ServicesCollector(Collector):
    name = "services"
    category = "Services"
    title = "Services & Scheduled Tasks"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Running services",
                        "systemctl list-units --type=service --state=running --no-pager --no-legend "
                        "2>/dev/null | head -n 40 || service --status-all 2>/dev/null"),
            self._check(executor, "Failed units",
                        "systemctl list-units --state=failed --no-pager --no-legend 2>/dev/null "
                        "|| echo 'no systemd'"),
            self._check(executor, "Services enabled at boot",
                        "systemctl list-unit-files --type=service --state=enabled --no-pager --no-legend "
                        "2>/dev/null | head -n 40"),
            self._check(executor, "System-wide cron jobs",
                        "cat /etc/crontab 2>/dev/null; ls -1 /etc/cron.d 2>/dev/null"),
            self._check(executor, "Per-user cron jobs",
                        "for u in $(cut -d: -f1 /etc/passwd); do "
                        "c=$(crontab -l -u \"$u\" 2>/dev/null); "
                        "[ -n \"$c\" ] && echo \"== $u ==\" && echo \"$c\"; done 2>/dev/null "
                        "| head -n 40"),
            self._check(executor, "systemd timers",
                        "systemctl list-timers --no-pager --no-legend 2>/dev/null | head -n 20"),
        ]
        return r
