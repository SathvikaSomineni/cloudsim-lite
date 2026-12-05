"""Domain models for CloudSim Lite."""
from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class JobStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SimulationParams:
    """Inputs describing a simulated cloud workload and its autoscaling policy."""

    duration_minutes: int = 60
    base_load: float = 100.0              # requests/second at the start and end
    peak_load: float = 400.0              # requests/second at the middle of the run
    min_instances: int = 1
    max_instances: int = 10
    capacity_per_instance: float = 100.0  # requests/second one instance can serve
    target_utilization: float = 0.6       # autoscaler aims for this utilization
    cost_per_instance_hour: float = 0.05  # USD
    seed: int = 42                        # makes runs reproducible

    def validate(self) -> None:
        if not 1 <= self.duration_minutes <= 1440:
            raise ValueError("duration_minutes must be between 1 and 1440")
        if self.base_load < 0 or self.peak_load < 0:
            raise ValueError("base_load and peak_load must be >= 0")
        if self.min_instances < 1:
            raise ValueError("min_instances must be >= 1")
        if self.max_instances < self.min_instances:
            raise ValueError("max_instances must be >= min_instances")
        if self.capacity_per_instance <= 0:
            raise ValueError("capacity_per_instance must be > 0")
        if not 0 < self.target_utilization <= 1:
            raise ValueError("target_utilization must be in (0, 1]")
        if self.cost_per_instance_hour < 0:
            raise ValueError("cost_per_instance_hour must be >= 0")

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "SimulationParams":
        data = data or {}
        if not isinstance(data, dict):
            raise ValueError("request body must be a JSON object")
        known = {f.name: f for f in fields(cls)}
        unknown = set(data) - set(known)
        if unknown:
            raise ValueError(f"unknown parameter(s): {', '.join(sorted(unknown))}")
        values: Dict[str, Any] = {}
        for name, value in data.items():
            caster = int if known[name].type in (int, "int") else float
            try:
                values[name] = caster(value)
            except (TypeError, ValueError):
                raise ValueError(f"{name} must be a number") from None
        params = cls(**values)
        params.validate()
        return params

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Job:
    params: Dict[str, Any]
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: JobStatus = JobStatus.PENDING
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    def touch(self) -> None:
        self.updated_at = utc_now()

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Job":
        data = dict(data)
        data["status"] = JobStatus(data["status"])
        return cls(**data)
