"""Package management and update-status collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class PackagesCollector(Collector):
    name = "packages"
    category = "Packages"
    title = "Packages & Security Updates"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Package manager",
                        "for p in apt dnf yum zypper pacman; do command -v $p >/dev/null && echo $p; done"),
            self._check(executor, "Pending updates (apt)",
                        "command -v apt >/dev/null && apt list --upgradable 2>/dev/null | tail -n +2 | head -n 40 "
                        "|| echo 'apt unavailable'", timeout=60),
            self._check(executor, "Pending updates (dnf/yum)",
                        "(command -v dnf >/dev/null && dnf -q check-update 2>/dev/null | head -n 40) "
                        "|| (command -v yum >/dev/null && yum -q check-update 2>/dev/null | head -n 40) "
                        "|| echo 'dnf/yum unavailable'", timeout=90),
            self._check(executor, "Installed package count",
                        "(command -v dpkg >/dev/null && dpkg -l 2>/dev/null | grep -c '^ii') "
                        "|| (command -v rpm >/dev/null && rpm -qa 2>/dev/null | wc -l) || echo 0"),
            self._check(executor, "Reboot required?",
                        "test -f /var/run/reboot-required && echo 'YES - reboot required' "
                        "|| (command -v needs-restarting >/dev/null && needs-restarting -r 2>/dev/null) "
                        "|| echo 'no indication'"),
            self._check(executor, "Automatic update configuration",
                        "cat /etc/apt/apt.conf.d/20auto-upgrades 2>/dev/null "
                        "|| systemctl is-enabled dnf-automatic.timer 2>/dev/null "
                        "|| echo 'no configuration found'"),
        ]
        return r
