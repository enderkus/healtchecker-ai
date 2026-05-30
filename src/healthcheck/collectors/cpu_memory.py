"""CPU, memory, and system-load collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class CpuMemoryCollector(Collector):
    name = "cpu_memory"
    category = "Resource Usage"
    title = "CPU, Memory & System Load"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "CPU summary", "lscpu 2>/dev/null | head -n 25"),
            self._check(executor, "Core count", "nproc"),
            self._check(executor, "Load average", "cat /proc/loadavg"),
            self._check(executor, "Memory usage", "free -h"),
            self._check(executor, "Swap usage", "swapon --show 2>/dev/null || echo 'no swap'"),
            self._check(executor, "Top CPU-consuming processes",
                        "ps -eo pid,comm,%cpu,%mem --sort=-%cpu 2>/dev/null | head -n 11"),
            self._check(executor, "Top memory-consuming processes",
                        "ps -eo pid,comm,%cpu,%mem --sort=-%mem 2>/dev/null | head -n 11"),
            self._check(executor, "Instant resource stats (vmstat)",
                        "vmstat 1 2 2>/dev/null | tail -n 3 || echo 'vmstat unavailable'"),
        ]
        return r
