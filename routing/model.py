"""Distances, route timing, cost and feasibility."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Fleet:
    trailer_cube: float = 3_400.0      # usable cubic feet
    max_duty_hours: float = 11.0
    mph: float = 45.0
    stop_minutes: float = 15.0         # fixed time per stop
    unload_cube_per_hour: float = 1_000.0
    circuity: float = 1.25             # road miles per straight-line mile
    cost_per_mile: float = 2.10
    cost_per_hour: float = 34.0
    cost_per_route: float = 95.0       # tractor, trailer and dispatch for the day


def distance_matrix(xy: np.ndarray, circuity: float) -> np.ndarray:
    """Road miles between every pair of points; row and column 0 is the DC."""
    d = np.sqrt(((xy[:, None, :] - xy[None, :, :]) ** 2).sum(axis=2))
    return d * circuity


def route_miles(route: list[int], dist: np.ndarray) -> float:
    """Miles for DC -> stops in order -> DC. Stops are indexes into dist (1-based; 0 is the DC)."""
    path = [0, *route, 0]
    return float(sum(dist[a, b] for a, b in zip(path, path[1:])))


def route_hours(route: list[int], dist: np.ndarray, cube: np.ndarray, fleet: Fleet) -> float:
    load = cube[route].sum()
    return route_miles(route, dist) / fleet.mph + len(route) * fleet.stop_minutes / 60 + load / fleet.unload_cube_per_hour


def feasible(route: list[int], dist: np.ndarray, cube: np.ndarray, fleet: Fleet) -> bool:
    return cube[route].sum() <= fleet.trailer_cube and route_hours(route, dist, cube, fleet) <= fleet.max_duty_hours


def plan_cost(routes: list[list[int]], dist: np.ndarray, cube: np.ndarray, fleet: Fleet) -> dict[str, float]:
    miles = sum(route_miles(r, dist) for r in routes)
    hours = sum(route_hours(r, dist, cube, fleet) for r in routes)
    return {"routes": len(routes), "miles": miles, "hours": hours,
            "cost": miles * fleet.cost_per_mile + hours * fleet.cost_per_hour + len(routes) * fleet.cost_per_route}
