"""Hardware, sensors, and disk-health collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class HardwareCollector(Collector):
    name = "hardware"
    category = "Hardware"
    title = "Hardware, Sensors & Disk Health"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "System / product info",
                        "(command -v dmidecode >/dev/null && "
                        "sudo -n dmidecode -t system 2>/dev/null | grep -E 'Manufacturer|Product|Serial') "
                        "|| cat /sys/class/dmi/id/product_name 2>/dev/null "
                        "|| echo 'not accessible (root may be required)'"),
            self._check(executor, "BIOS / firmware info",
                        "(command -v dmidecode >/dev/null && "
                        "sudo -n dmidecode -t bios 2>/dev/null | grep -E 'Vendor|Version|Release Date') "
                        "|| echo 'not accessible (root may be required)'"),
            self._check(executor, "PCI devices (summary)",
                        "lspci 2>/dev/null | head -n 25 || echo 'lspci unavailable'"),
            self._check(executor, "Temperature / sensor readings",
                        "command -v sensors >/dev/null && sensors 2>/dev/null | head -n 30 "
                        "|| echo 'lm-sensors not present'"),
            self._check(executor, "Disk SMART health",
                        "for d in $(lsblk -dno NAME,TYPE 2>/dev/null | awk '$2==\"disk\"{print $1}'); do "
                        "command -v smartctl >/dev/null && "
                        "echo \"== /dev/$d ==\" && "
                        "sudo -n smartctl -H /dev/$d 2>/dev/null | grep -Ei 'result|health'; "
                        "done || echo 'smartctl not present / root required'", timeout=45),
            self._check(executor, "Memory hardware (dmidecode)",
                        "(command -v dmidecode >/dev/null && "
                        "sudo -n dmidecode -t memory 2>/dev/null | grep -E 'Size|Speed|Type:' | head -n 20) "
                        "|| echo 'not accessible (root may be required)'"),
        ]
        return r
