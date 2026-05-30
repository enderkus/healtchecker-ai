"""Security hardening posture collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class SecurityCollector(Collector):
    name = "security"
    category = "Security"
    title = "Security & Hardening"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Firewall status",
                        "(command -v ufw >/dev/null && ufw status verbose 2>/dev/null) "
                        "|| (command -v firewall-cmd >/dev/null && firewall-cmd --state 2>/dev/null "
                        "&& firewall-cmd --list-all 2>/dev/null) "
                        "|| (iptables -S 2>/dev/null | head -n 30) || echo 'undetermined'"),
            self._check(executor, "SSH server configuration (critical keys)",
                        "grep -Ei '^(PermitRootLogin|PasswordAuthentication|PubkeyAuthentication|"
                        "Port|PermitEmptyPasswords|X11Forwarding|MaxAuthTries|Protocol)' "
                        "/etc/ssh/sshd_config 2>/dev/null || echo 'sshd_config not readable'"),
            self._check(executor, "SELinux status",
                        "command -v getenforce >/dev/null && getenforce 2>/dev/null || echo 'SELinux not present'"),
            self._check(executor, "AppArmor status",
                        "command -v aa-status >/dev/null && aa-status --enabled 2>/dev/null "
                        "&& echo 'AppArmor enabled' || echo 'AppArmor not present/enabled'"),
            self._check(executor, "fail2ban status",
                        "command -v fail2ban-client >/dev/null && fail2ban-client status 2>/dev/null "
                        "|| echo 'fail2ban not present'"),
            self._check(executor, "Kernel hardening (sysctl)",
                        "sysctl net.ipv4.ip_forward net.ipv4.conf.all.rp_filter "
                        "kernel.randomize_va_space net.ipv4.tcp_syncookies 2>/dev/null"),
            self._check(executor, "SUID/SGID files (sample)",
                        "find / -xdev -perm /6000 -type f 2>/dev/null | head -n 30", timeout=90),
            self._check(executor, "World-writable directories (excluding sticky bit)",
                        "find / -xdev -type d -perm -0002 ! -perm -1000 2>/dev/null | head -n 20",
                        timeout=90),
            self._check(executor, "Recent auth log events",
                        "tail -n 20 /var/log/auth.log 2>/dev/null "
                        "|| journalctl -u ssh -n 20 --no-pager 2>/dev/null "
                        "|| echo 'log not accessible'"),
        ]
        return r
