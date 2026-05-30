"""Executor that runs commands on the local machine."""

from __future__ import annotations

import shutil
import socket
import subprocess
import time

from healthcheck.config import TargetConfig
from healthcheck.executors.base import CommandResult, Executor


class LocalExecutor(Executor):
    """Runs commands through the local shell (bash)."""

    def __init__(self, target: TargetConfig) -> None:
        self._target = target
        self._shell = shutil.which("bash") or "/bin/sh"

    @property
    def description(self) -> str:
        return f"local machine ({socket.gethostname()})"

    def run(self, command: str, timeout: int = 30) -> CommandResult:
        final_cmd = self._wrap_sudo(command)
        start = time.perf_counter()
        try:
            proc = subprocess.run(
                final_cmd,
                shell=True,
                executable=self._shell,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            duration = (time.perf_counter() - start) * 1000
            return CommandResult(
                command=command,
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                duration_ms=duration,
            )
        except subprocess.TimeoutExpired as exc:
            duration = (time.perf_counter() - start) * 1000
            return CommandResult(
                command=command,
                exit_code=124,
                stdout=exc.stdout or "" if isinstance(exc.stdout, str) else "",
                stderr=f"Command did not finish within {timeout}s (timed out).",
                duration_ms=duration,
                timed_out=True,
            )

    def _wrap_sudo(self, command: str) -> str:
        if self._target.sudo:
            if self._target.sudo_password:
                # Pass the password to sudo via stdin.
                safe = self._target.sudo_password.replace("'", "'\\''")
                return f"echo '{safe}' | sudo -S -p '' bash -c {_shell_quote(command)}"
            return f"sudo -n bash -c {_shell_quote(command)}"
        return command


def _shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"
