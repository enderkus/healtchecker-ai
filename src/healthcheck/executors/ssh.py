"""Executor that runs commands on a remote server over SSH (paramiko)."""

from __future__ import annotations

import time

import paramiko

from healthcheck.config import KnownHostsPolicy, TargetConfig
from healthcheck.executors.base import CommandResult, Executor


class SSHExecutor(Executor):
    """Runs commands on a remote server via SSH.

    The connection is lazy: it is established on the first command and closed
    via close().
    """

    def __init__(self, target: TargetConfig) -> None:
        self._target = target
        self._client: paramiko.SSHClient | None = None

    @property
    def description(self) -> str:
        user = self._target.username or "?"
        return f"remote server ({user}@{self._target.host}:{self._target.port})"

    def _connect(self) -> paramiko.SSHClient:
        if self._client is not None:
            return self._client

        client = paramiko.SSHClient()
        client.load_system_host_keys()
        if self._target.known_hosts_policy == KnownHostsPolicy.AUTO_ADD:
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        else:
            client.set_missing_host_key_policy(paramiko.RejectPolicy())

        client.connect(
            hostname=self._target.host,
            port=self._target.port,
            username=self._target.username,
            password=self._target.password,
            key_filename=self._target.expanded_key_filename(),
            timeout=15,
            allow_agent=True,
            look_for_keys=True,
        )
        self._client = client
        return client

    def run(self, command: str, timeout: int = 30) -> CommandResult:
        final_cmd = self._wrap_sudo(command)
        start = time.perf_counter()
        try:
            client = self._connect()
            stdin, stdout, stderr = client.exec_command(final_cmd, timeout=timeout)
            if self._target.sudo and self._target.sudo_password:
                stdin.write(self._target.sudo_password + "\n")
                stdin.flush()
            exit_code = stdout.channel.recv_exit_status()
            out = stdout.read().decode("utf-8", errors="replace")
            err = stderr.read().decode("utf-8", errors="replace")
            duration = (time.perf_counter() - start) * 1000
            return CommandResult(
                command=command,
                exit_code=exit_code,
                stdout=out,
                stderr=err,
                duration_ms=duration,
            )
        except (paramiko.SSHException, TimeoutError, OSError) as exc:
            duration = (time.perf_counter() - start) * 1000
            timed_out = isinstance(exc, TimeoutError)
            return CommandResult(
                command=command,
                exit_code=255,
                stdout="",
                stderr=f"SSH error: {exc}",
                duration_ms=duration,
                timed_out=timed_out,
            )

    def _wrap_sudo(self, command: str) -> str:
        if self._target.sudo:
            if self._target.sudo_password:
                return f"sudo -S -p '' bash -c {_shell_quote(command)}"
            return f"sudo -n bash -c {_shell_quote(command)}"
        return command

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None


def _shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"
