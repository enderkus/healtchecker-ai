"""Command execution layer: run commands on local and remote (SSH) targets."""

from healthcheck.config import TargetConfig, TargetMode
from healthcheck.executors.base import CommandResult, Executor
from healthcheck.executors.local import LocalExecutor
from healthcheck.executors.ssh import SSHExecutor


def build_executor(target: TargetConfig) -> Executor:
    """Build the appropriate Executor instance for the given target config."""
    if target.mode == TargetMode.SSH:
        return SSHExecutor(target)
    return LocalExecutor(target)


__all__ = [
    "CommandResult",
    "Executor",
    "LocalExecutor",
    "SSHExecutor",
    "build_executor",
]
