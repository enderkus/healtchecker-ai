"""Collector abstraction, data models, and registry."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from healthcheck.executors.base import CommandResult, Executor


@dataclass
class Check:
    """A single inspection step: one command and its result."""

    title: str
    command: str
    result: CommandResult
    note: str | None = None

    @property
    def ok(self) -> bool:
        return self.result.ok


@dataclass
class CollectionResult:
    """Category-level collection output produced by a collector."""

    name: str
    category: str
    title: str
    checks: list[Check] = field(default_factory=list)
    error: str | None = None

    @property
    def has_data(self) -> bool:
        return bool(self.checks) and self.error is None


class Collector(ABC):
    """Abstract base for a unit that collects data in a specific category."""

    #: Unique machine-readable name (e.g. "system").
    name: str = ""
    #: Human-readable category label (e.g. "System Information").
    category: str = ""
    #: Section title used in the report.
    title: str = ""

    @abstractmethod
    def collect(self, executor: Executor) -> CollectionResult:
        """Collect the relevant data from the target."""

    # --- Helpers available to subclasses ---

    def _new_result(self) -> CollectionResult:
        return CollectionResult(name=self.name, category=self.category, title=self.title)

    @staticmethod
    def _check(executor: Executor, title: str, command: str, timeout: int = 30) -> Check:
        """Run a command and build a Check from it."""
        result = executor.run(command, timeout=timeout)
        return Check(title=title, command=command, result=result)


# --- Registry --------------------------------------------------------------

_REGISTRY: dict[str, type[Collector]] = {}


def register(collector_cls: type[Collector]) -> type[Collector]:
    """Decorator that adds a collector class to the registry."""
    if not collector_cls.name:
        raise ValueError(f"{collector_cls.__name__} must define a 'name'.")
    if collector_cls.name in _REGISTRY:
        raise ValueError(f"A collector named '{collector_cls.name}' is already registered.")
    _REGISTRY[collector_cls.name] = collector_cls
    return collector_cls


def get_registry() -> dict[str, type[Collector]]:
    return dict(_REGISTRY)


def resolve_collectors(names: list[str] | None) -> list[Collector]:
    """Return collector instances for the given names; all of them if empty."""
    if not names:
        return [cls() for cls in _REGISTRY.values()]
    instances: list[Collector] = []
    for name in names:
        if name not in _REGISTRY:
            available = ", ".join(_REGISTRY) or "(none)"
            raise KeyError(f"Collector '{name}' not found. Available: {available}")
        instances.append(_REGISTRY[name]())
    return instances
