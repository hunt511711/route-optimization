"""Generate stores around one fictional DC, their weekly cube, delivery days and today's routes.

Coordinates are in miles on a flat grid with the DC at (0, 0), so no real geography is used.
Today's routes are what a network looks like after years of adding stores: delivery days were
set when each store opened, and each day's stores are swept by angle into trucks.

    python generator/generate_data.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from routing.model import Fleet, route_hours, distance_matrix  # noqa: E402

SEED = 1618
OUT = ROOT / "data"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
TOWNS = ["Ashford", "Bellmont", "Cedar Bluff", "Dunmore", "Elkview", "Fairhaven", "Glenrock", "Hollis",
         "Ironwood", "Juniper", "Kestrel", "Lakemont", "Millbrook", "Northgate"]


def legacy_routes(day_stores: list[int], xy: np.ndarray, cube: np.ndarray, dist: np.ndarray, fleet: Fleet) -> list[list[int]]:
    """Sweep stores by angle around the DC and start a new truck when the next stop would not fit."""
    order = sorted(day_stores, key=lambda s: np.arctan2(xy[s, 1], xy[s, 0]))
    routes, cur = [], []
    for s in order:
        cand = cur + [s]
        if cur and (cube[cand].sum() > fleet.trailer_cube or route_hours(cand, dist, cube, fleet) > fleet.max_duty_hours):
            routes.append(cur)
            cur = [s]
        else:
            cur = cand
    if cur:
        routes.append(cur)
    return routes


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(exist_ok=True)
    fleet = Fleet()
    rows = []
    sid = 1
    for town in TOWNS:
        r, a = rng.uniform(15, 105), rng.uniform(0, 2 * np.pi)
        cx, cy = r * np.cos(a), r * np.sin(a)
        for _ in range(int(rng.integers(5, 17))):
            rows.append({"store_id": f"S{sid:04d}", "town": town,
                         "x_mi": round(cx + rng.normal(0, 6), 2), "y_mi": round(cy + rng.normal(0, 6), 2),
                         "weekly_cube": int(np.clip(rng.lognormal(np.log(520), 0.55), 120, 2_200)),
                         "delivery_day": DAYS[int(rng.integers(0, 5))]})
            sid += 1
    stores = pd.DataFrame(rows)
    stores.to_csv(OUT / "stores.csv", index=False)
    pd.DataFrame([{"dc_code": "DC02", "dc_name": "DC02 Maple Falls", "x_mi": 0.0, "y_mi": 0.0}]).to_csv(OUT / "dc.csv", index=False)

    xy = np.vstack([[0, 0], stores[["x_mi", "y_mi"]].to_numpy()])
    cube = np.concatenate([[0], stores.weekly_cube.to_numpy()])
    dist = distance_matrix(xy, fleet.circuity)
    out = []
    for day in DAYS:
        idx = [i + 1 for i in stores.index[stores.delivery_day == day]]
        for rnum, route in enumerate(legacy_routes(idx, xy, cube, dist, fleet), 1):
            for seq, s in enumerate(route, 1):
                out.append({"day": day, "route_id": f"{day}-{rnum:02d}", "stop_seq": seq, "store_id": stores.store_id[s - 1]})
    pd.DataFrame(out).to_csv(OUT / "current_routes.csv", index=False)
    print(f"{len(stores)} stores in {len(TOWNS)} towns, {pd.DataFrame(out).route_id.nunique()} current routes a week")


if __name__ == "__main__":
    main()
