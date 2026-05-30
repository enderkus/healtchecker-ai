"""Network configuration and connectivity collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class NetworkCollector(Collector):
    name = "network"
    category = "Network"
    title = "Network Configuration & Listening Ports"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Network interfaces", "ip -br addr 2>/dev/null || ifconfig -a"),
            self._check(executor, "Routing table", "ip route 2>/dev/null || route -n"),
            self._check(executor, "Listening TCP/UDP ports",
                        "ss -tulpnH 2>/dev/null || netstat -tulpn 2>/dev/null"),
            self._check(executor, "Established connection counts",
                        "ss -tan 2>/dev/null | awk 'NR>1{print $1}' | sort | uniq -c"),
            self._check(executor, "DNS configuration", "cat /etc/resolv.conf 2>/dev/null"),
            self._check(executor, "Hosts file", "cat /etc/hosts 2>/dev/null"),
            self._check(executor, "ARP / neighbor table", "ip neigh 2>/dev/null | head -n 20"),
            self._check(executor, "Outbound connectivity test",
                        "ping -c1 -W2 8.8.8.8 >/dev/null 2>&1 && echo 'reachable' || echo 'unreachable'"),
        ]
        return r
