import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from routing.days import assign_days  # noqa: E402
from routing.model import Fleet, distance_matrix, feasible, route_miles  # noqa: E402
from routing.solve import savings, solve, two_opt  # noqa: E402

FLEET = Fleet()


def square():
    xy = np.array([[0, 0], [10, 0], [10, 10], [0, 10]], dtype=float)
    return distance_matrix(xy, 1.0)


def test_route_miles_closes_the_loop():
    assert route_miles([1, 2, 3], square()) == 40


def test_two_opt_fixes_a_crossing():
    d = square()
    assert route_miles([2, 1, 3], d) > route_miles(two_opt([2, 1, 3], d), d) == 40


def test_savings_respects_trailer_cube():
    d = square()
    cube = np.array([0, 2000, 2000, 2000], dtype=float)
    routes = savings([1, 2, 3], d, cube, FLEET)
    assert all(cube[r].sum() <= FLEET.trailer_cube for r in routes)
    assert sorted(s for r in routes for s in r) == [1, 2, 3]


def test_solver_merges_small_nearby_stops():
    rng = np.random.default_rng(0)
    xy = np.vstack([[0, 0], rng.normal(30, 3, (8, 2))])
    d = distance_matrix(xy, 1.25)
    cube = np.array([0] + [300] * 8, dtype=float)
    routes = solve(list(range(1, 9)), d, cube, FLEET)
    assert len(routes) == 1 and feasible(routes[0], d, cube, FLEET)


def test_assign_days_levels_trucks_and_keeps_days():
    routes = [[1, 2], [3], [4], [5], [6], [7]]
    current = {1: "Mon", 2: "Mon", 3: "Mon", 4: "Tue", 5: "Wed", 6: "Thu", 7: "Fri"}
    days = assign_days(routes, current)
    assert days[0] == "Mon"
    assert max(pd.Series(days).value_counts()) <= 2


def test_every_plan_serves_every_store_once():
    plans = pd.read_csv(ROOT / "output/route_plans.csv")
    stores = pd.read_csv(ROOT / "data/stores.csv")
    for _, p in plans.groupby("plan"):
        assert sorted(p.store_id) == sorted(stores.store_id)
        assert (p.groupby("route_id").route_cube.first() <= FLEET.trailer_cube).all()
        assert (p.groupby("route_id").route_hours.first() <= FLEET.max_duty_hours).all()
