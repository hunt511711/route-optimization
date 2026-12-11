"""Compare today's routes with two optimized plans.

    python analysis/run_routing.py

Plan A keeps every store's delivery day and re-routes each day.
Plan B also lets delivery days change, so stores near each other share a truck.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from routing.days import DAYS, assign_days  # noqa: E402
from routing.model import Fleet, distance_matrix, feasible, plan_cost, route_hours, route_miles  # noqa: E402
from routing.solve import solve  # noqa: E402

DATA, OUT, DOCS = ROOT / "data", ROOT / "output", ROOT / "docs"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    fleet = Fleet()
    stores = pd.read_csv(DATA / "stores.csv")
    current = pd.read_csv(DATA / "current_routes.csv")
    xy = np.vstack([[0, 0], stores[["x_mi", "y_mi"]].to_numpy()])
    cube = np.concatenate([[0], stores.weekly_cube.to_numpy()])
    dist = distance_matrix(xy, fleet.circuity)
    pos = {s: i + 1 for i, s in enumerate(stores.store_id)}
    day_of = {i + 1: d for i, d in enumerate(stores.delivery_day)}

    plans: dict[str, list[tuple[str, list[int]]]] = {}
    plans["Current"] = [(g.day.iloc[0], [pos[s] for s in g.sort_values("stop_seq").store_id])
                        for _, g in current.groupby("route_id")]
    plans["A: re-route, keep days"] = [(d, r) for d in DAYS
                                       for r in solve([s for s, x in day_of.items() if x == d], dist, cube, fleet)]
    week = solve(list(day_of), dist, cube, fleet)
    plans["B: re-route and re-balance days"] = list(zip(assign_days(week, day_of), week))

    summary, stops = [], []
    for name, plan in plans.items():
        routes = [r for _, r in plan]
        assert all(feasible(r, dist, cube, fleet) for r in routes), name
        assert sorted(s for r in routes for s in r) == sorted(day_of), name
        c = plan_cost(routes, dist, cube, fleet)
        per_day = pd.Series([d for d, _ in plan]).value_counts().reindex(DAYS, fill_value=0)
        moved = sum(1 for d, r in plan for s in r if d != day_of[s])
        summary.append({"plan": name, "routes_per_week": c["routes"], "tractors_needed": int(per_day.max()),
                        "miles_per_week": round(c["miles"]), "driver_hours_per_week": round(c["hours"], 1),
                        "cost_per_week": round(c["cost"]), "stops_per_route": round(len(day_of) / c["routes"], 2),
                        "avg_trailer_fill": round(cube.sum() / (c["routes"] * fleet.trailer_cube), 3),
                        "stores_changing_day": moved})
        for d, r in sorted(plan, key=lambda x: DAYS.index(x[0])):
            rid = f"{name[0]}-{d}-{len([1 for s in stops if s['plan'] == name and s['day'] == d and s['stop_seq'] == 1]) + 1:02d}"
            for seq, s in enumerate(r, 1):
                stops.append({"plan": name, "day": d, "route_id": rid, "stop_seq": seq, "store_id": stores.store_id[s - 1],
                              "route_miles": round(route_miles(r, dist), 1),
                              "route_hours": round(route_hours(r, dist, cube, fleet), 2),
                              "route_cube": int(cube[r].sum())})
    summary = pd.DataFrame(summary)
    summary.to_csv(OUT / "plan_summary.csv", index=False)
    pd.DataFrame(stops).to_csv(OUT / "route_plans.csv", index=False)

    base = summary.iloc[0]
    lines = ["# Routing results (synthetic data)", "",
             f"{len(day_of)} stores, one delivery a week each, from one DC. Trailer {fleet.trailer_cube:,.0f} cubic feet, "
             f"{fleet.max_duty_hours:.0f}-hour duty limit, ${fleet.cost_per_mile:.2f} a mile, ${fleet.cost_per_hour:.0f} a driver hour, "
             f"${fleet.cost_per_route:.0f} per route dispatched.", "",
             summary.to_markdown(index=False), ""]
    for _, r in summary.iloc[1:].iterrows():
        save = base.cost_per_week - r.cost_per_week
        lines.append(f"- **{r.plan}** saves **${save:,.0f} a week (${save * 52:,.0f} a year, {save / base.cost_per_week:.0%})**, "
                     f"{base.miles_per_week - r.miles_per_week:,.0f} miles a week, and needs {int(r.tractors_needed)} tractors on the busiest day "
                     f"instead of {int(base.tractors_needed)}. {int(r.stores_changing_day)} stores change delivery day.")
    (DOCS / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
