"""User, session, and privilege collector."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class UsersCollector(Collector):
    name = "users"
    category = "Users"
    title = "Users, Sessions & Privileges"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Currently logged-in users", "who 2>/dev/null"),
            self._check(executor, "Users with an interactive shell",
                        "getent passwd | awk -F: '$7 ~ /(bash|sh|zsh|ksh)$/ {print $1\" -> \"$7}'"),
            self._check(executor, "UID 0 (root-privileged) accounts",
                        "awk -F: '$3==0{print $1}' /etc/passwd"),
            self._check(executor, "sudo/wheel group members",
                        "getent group sudo wheel admin 2>/dev/null"),
            self._check(executor, "Accounts without a password (shadow)",
                        "sudo -n awk -F: '($2==\"\"){print $1}' /etc/shadow 2>/dev/null "
                        "|| echo 'no access (root/sudo required)'"),
            self._check(executor, "Recent successful logins", "last -n 10 2>/dev/null"),
            self._check(executor, "Recent failed logins",
                        "lastb -n 10 2>/dev/null || echo 'no access (root/sudo required)'"),
            self._check(executor, "Password aging policy", "cat /etc/login.defs 2>/dev/null | grep -E '^PASS_'"),
        ]
        return r
