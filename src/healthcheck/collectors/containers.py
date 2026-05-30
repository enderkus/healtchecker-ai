"""Container runtime collector (Docker / Podman)."""

from __future__ import annotations

from healthcheck.collectors.base import Collector, CollectionResult, register
from healthcheck.executors.base import Executor


@register
class ContainersCollector(Collector):
    name = "containers"
    category = "Containers"
    title = "Container Runtimes"

    def collect(self, executor: Executor) -> CollectionResult:
        r = self._new_result()
        r.checks = [
            self._check(executor, "Detected container runtimes",
                        "for c in docker podman containerd nerdctl; do "
                        "command -v $c >/dev/null && echo $c; done "
                        "|| echo 'none'"),
            self._check(executor, "Running Docker containers",
                        "command -v docker >/dev/null && "
                        "docker ps --format '{{.Names}}\\t{{.Image}}\\t{{.Status}}' 2>/dev/null "
                        "|| echo 'docker not present / no access'", timeout=30),
            self._check(executor, "Docker images",
                        "command -v docker >/dev/null && "
                        "docker images --format '{{.Repository}}:{{.Tag}}\\t{{.Size}}' 2>/dev/null | head -n 20 "
                        "|| echo 'docker not present / no access'", timeout=30),
            self._check(executor, "Docker daemon info (summary)",
                        "command -v docker >/dev/null && "
                        "docker info --format 'Containers: {{.Containers}}, Running: {{.ContainersRunning}}, "
                        "Images: {{.Images}}, Storage: {{.Driver}}' 2>/dev/null "
                        "|| echo 'docker not present / no access'", timeout=30),
            self._check(executor, "Running Podman containers",
                        "command -v podman >/dev/null && "
                        "podman ps --format '{{.Names}}\\t{{.Image}}\\t{{.Status}}' 2>/dev/null "
                        "|| echo 'podman not present'", timeout=30),
        ]
        return r
