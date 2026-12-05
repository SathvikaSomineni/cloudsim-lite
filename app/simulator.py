"""A small, deterministic cloud autoscaling simulator."""
from __future__ import annotations

import math
import random
from typing import Any, Dict, List

from .models import SimulationParams


class CloudSimulator:
    """Simulates a service fleet reacting to a changing request load.

    Each simulated minute the demand is generated, served by the current
    instances, and the autoscaler picks the instance count for the next minute.
    Scale-out is immediate; scale-in removes at most one instance per minute
    to avoid flapping.
    """

    def __init__(self, params: SimulationParams):
        params.validate()
        self.params = params
        self._rng = random.Random(params.seed)

    def demand_at(self, minute: int) -> float:
        p = self.params
        span = max(1, p.duration_minutes - 1)
        shape = math.sin(math.pi * minute / span)  # 0 -> 1 -> 0 across the run
        load = p.base_load + (p.peak_load - p.base_load) * shape
        noise = self._rng.uniform(-0.05, 0.05) * load
        return max(0.0, load + noise)

    def next_instance_count(self, current: int, demand: float) -> int:
        p = self.params
        desired = math.ceil(demand / (p.capacity_per_instance * p.target_utilization))
        desired = max(p.min_instances, min(p.max_instances, desired))
        if desired >= current:
            return desired
        return max(desired, current - 1)

    def run(self) -> Dict[str, Any]:
        p = self.params
        instances = p.min_instances
        timeline: List[Dict[str, Any]] = []
        total_cost = total_demand = total_dropped = 0.0
        scaling_events = 0

        for minute in range(p.duration_minutes):
            demand = self.demand_at(minute)
            capacity = instances * p.capacity_per_instance
            served = min(demand, capacity)
            dropped = demand - served
            utilization = served / capacity

            timeline.append(
                {
                    "minute": minute,
                    "demand_rps": round(demand, 2),
                    "instances": instances,
                    "utilization": round(utilization, 3),
                    "dropped_rps": round(dropped, 2),
                }
            )
            total_cost += instances * p.cost_per_instance_hour / 60
            total_demand += demand
            total_dropped += dropped

            new_count = self.next_instance_count(instances, demand)
            if new_count != instances:
                scaling_events += 1
            instances = new_count

        return {
            "summary": {
                "peak_instances": max(t["instances"] for t in timeline),
                "average_utilization": round(
                    sum(t["utilization"] for t in timeline) / len(timeline), 3
                ),
                "total_cost_usd": round(total_cost, 4),
                "dropped_request_ratio": round(
                    total_dropped / total_demand if total_demand else 0.0, 4
                ),
                "scaling_events": scaling_events,
            },
            "timeline": timeline,
        }
