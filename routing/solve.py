"""Clarke-Wright savings to build routes, then 2-opt and relocate moves to improve them."""
from __future__ import annotations

import numpy as np

from routing.model import Fleet, feasible, route_miles


def savings(stops: list[int], dist: np.ndarray, cube: np.ndarray, fleet: Fleet) -> list[list[int]]:
    """Start with one route per stop and merge route ends in order of the miles saved."""
    routes = {s: [s] for s in stops}            # route id -> stops
    owner = {s: s for s in stops}                # stop -> route id
    pairs = [(dist[0, i] + dist[0, j] - dist[i, j], i, j) for k, i in enumerate(stops) for j in stops[k + 1:]]
    for save, i, j in sorted(pairs, reverse=True):
        if save <= 0:
            break
        ri, rj = owner[i], owner[j]
        if ri == rj:
            continue
        a, b = routes[ri], routes[rj]
        # i and j must each sit at an end of their route; orient so a ends with i and b starts with j
        if a[-1] != i:
            if a[0] == i:
                a = a[::-1]
            else:
                continue
        if b[0] != j:
            if b[-1] == j:
                b = b[::-1]
            else:
                continue
        merged = a + b
        if not feasible(merged, dist, cube, fleet):
            continue
        routes[ri] = merged
        del routes[rj]
        for s in b:
            owner[s] = ri
    return list(routes.values())


def two_opt(route: list[int], dist: np.ndarray) -> list[int]:
    """Reverse segments while it shortens the route."""
    best = route[:]
    improved = True
    while improved:
        improved = False
        path = [0, *best, 0]
        for i in range(1, len(path) - 2):
            for k in range(i + 1, len(path) - 1):
                delta = (dist[path[i - 1], path[k]] + dist[path[i], path[k + 1]]
                         - dist[path[i - 1], path[i]] - dist[path[k], path[k + 1]])
                if delta < -1e-9:
                    path[i:k + 1] = path[i:k + 1][::-1]
                    improved = True
        best = path[1:-1]
    return best


def relocate(routes: list[list[int]], dist: np.ndarray, cube: np.ndarray, fleet: Fleet) -> list[list[int]]:
    """Move single stops to the cheapest feasible position on another route; drop emptied routes."""
    routes = [r[:] for r in routes]
    improved = True
    while improved:
        improved = False
        for ri, r in enumerate(routes):
            for s in list(r):
                base = route_miles(r, dist)
                without = [x for x in r if x != s]
                gain = base - route_miles(without, dist)
                best = None
                for rj, other in enumerate(routes):
                    if rj == ri:
                        continue
                    for pos in range(len(other) + 1):
                        cand = other[:pos] + [s] + other[pos:]
                        add = route_miles(cand, dist) - route_miles(other, dist)
                        if add < gain - 1e-6 and (best is None or add < best[0]) and feasible(cand, dist, cube, fleet):
                            best = (add, rj, cand)
                if best:
                    routes[best[1]] = best[2]
                    routes[ri] = r = without
                    improved = True
        routes = [r for r in routes if r]
    return routes


def solve(stops: list[int], dist: np.ndarray, cube: np.ndarray, fleet: Fleet) -> list[list[int]]:
    routes = savings(stops, dist, cube, fleet)
    routes = relocate([two_opt(r, dist) for r in routes], dist, cube, fleet)
    return [two_opt(r, dist) for r in routes]
