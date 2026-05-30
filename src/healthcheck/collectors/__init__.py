"""Collector registrations. Importing this module registers all collectors."""

from healthcheck.collectors.base import (
    Check,
    Collector,
    CollectionResult,
    get_registry,
    register,
    resolve_collectors,
)

# Side effect: the imports below register collectors in the registry.
from healthcheck.collectors import (  # noqa: F401  (imported for registration)
    certificates,
    containers,
    cpu_memory,
    hardware,
    logs,
    network,
    packages,
    security,
    services,
    storage,
    system,
    time_sync,
    users,
)

__all__ = [
    "Check",
    "Collector",
    "CollectionResult",
    "get_registry",
    "register",
    "resolve_collectors",
]
