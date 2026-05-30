"""Time synchronization collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class TimeSyncCollector(Collector):
    name = "time_sync"
    category = "Time Sync"
    title = "Time Synchronization"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Clock and sync status (timedatectl)",
                        "timedatectl 2>/dev/null || echo 'timedatectl unavailable'"),
            self._check(executor, "systemd-timesyncd status",
                        "systemctl is-active systemd-timesyncd 2>/dev/null; "
                        "timedatectl show-timesync 2>/dev/null | head -n 15 "
                        "|| echo 'timesyncd not in use'"),
            self._check(executor, "chrony tracking",
                        "command -v chronyc >/dev/null && chronyc tracking 2>/dev/null "
                        "|| echo 'chrony not present'"),
            self._check(executor, "chrony sources",
                        "command -v chronyc >/dev/null && chronyc sources -v 2>/dev/null | head -n 20 "
                        "|| echo 'chrony not present'"),
            self._check(executor, "ntpd peers",
                        "command -v ntpq >/dev/null && ntpq -p 2>/dev/null "
                        "|| echo 'ntpd not present'"),
        ]
        return r
