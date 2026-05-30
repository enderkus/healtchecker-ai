"""Disk, filesystem, and storage collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class StorageCollector(Collector):
    name = "storage"
    category = "Storage"
    title = "Disks & Filesystems"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Filesystem usage", "df -hT -x tmpfs -x devtmpfs 2>/dev/null"),
            self._check(executor, "Inode usage", "df -i -x tmpfs -x devtmpfs 2>/dev/null"),
            self._check(executor, "Block devices", "lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT 2>/dev/null"),
            self._check(executor, "Mounted filesystems",
                        "mount | grep -vE '^(proc|sys|cgroup|tmpfs|devtmpfs|udev)' | head -n 30"),
            self._check(executor, "fstab contents", "cat /etc/fstab 2>/dev/null | grep -vE '^\\s*#'"),
            self._check(executor, "RAID status", "cat /proc/mdstat 2>/dev/null || echo 'no RAID'"),
            self._check(executor, "LVM volumes", "lvs 2>/dev/null || echo 'no LVM / not accessible'"),
            self._check(executor, "Largest /var subdirectories",
                        "du -xhd1 /var 2>/dev/null | sort -rh | head -n 10", timeout=60),
        ]
        return r
