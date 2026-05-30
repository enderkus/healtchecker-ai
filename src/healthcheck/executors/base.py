"""Executor abstraction and command-result data model."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class CommandResult:
    """Result of executing a single command."""

    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out

    @property
    def output(self) -> str:
        """Prefer stdout, fall back to stderr (stripped)."""
        out = self.stdout.strip()
        return out if out else self.stderr.strip()


class Executor(ABC):
    """Abstract interface for running commands against a target."""

    @abstractmethod
    def run(self, command: str, timeout: int = 30) -> CommandResult:
        """Run the given shell command and return its result."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of the target (used in report headers)."""

    def close(self) -> None:  # noqa: B027 - optional override
        """Release any open resources (if any)."""

    def __enter__(self) -> "Executor":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
