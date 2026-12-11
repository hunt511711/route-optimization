# Route Optimization

Rebuild the weekly delivery routes from one distribution center to 141 stores, and show what it is worth to re-route each day and to let stores change delivery day. Everything runs on seeded synthetic data.

![Route maps](images/route_maps.png)

## The problem

The DC runs 35 store routes a week. Delivery days were set when each store opened, so a single day's trucks fan out in every direction, and a store 90 miles west can share a truck with nothing nearby. Transportation wants to know:

- how much a better sequence saves if every store keeps its day;
- how much more is possible if delivery days change, and how many stores that touches;
- how many tractors the busiest day needs under each plan.

## Approach

1. **Synthetic network** (`generator/generate_data.py`). 141 stores in 14 towns on a flat grid in miles (no real geography), each with a weekly cube between 120 and 2,200 cubic feet and a fixed delivery day. Today's routes sweep each day's stores by angle around the DC and start a new truck when the next stop would not fit.
2. **Cost and constraints** (`routing/model.py`). Road miles are straight-line × 1.25. A route must fit a 3,400 cubic foot trailer and an 11-hour duty day: driving at 45 mph, 15 minutes per stop and unloading 1,000 cubic feet an hour. Cost is $2.10 a mile, $34 a driver hour and $95 per route dispatched.
3. **Solver** (`routing/solve.py`), written from scratch:
   - Clarke-Wright savings builds routes by merging the pairs of stops that save the most miles, if the merged route stays within cube and hours.
   - 2-opt removes crossings inside each route.
   - Relocate moves single stops to a cheaper feasible spot on another route and drops routes that empty out.
4. **Two plans** (`analysis/run_routing.py`):
   - **A: keep days.** Re-route each weekday's stores.
   - **B: re-balance days.** Route the whole week as one problem, then give each route a weekday (`routing/days.py`), keeping trucks per day level and keeping each route on the day most of its stores already have.

## Results

![Weekly cost](images/weekly_cost.png)

| Plan | Routes a week | Tractors on busiest day | Miles a week | Driver hours | Cost a week | Trailer fill | Stores changing day |
|---|---:|---:|---:|---:|---:|---:|---:|
| Today | 35 | 9 | 9,545 | 336 | $34,794 | 75% | 0 |
| A: re-route, keep days | 35 | 9 | 8,350 | 309 | $31,380 | 75% | 0 |
| B: re-route, re-balance days | 29 | 6 | 5,561 | 248 | $22,847 | 90% | 83 |

- **Keeping every delivery day**, better sequencing saves **$3,400 a week ($178k a year, 10%)** and 1,200 miles a week. No store notices.
- **Letting days move** saves **$11,900 a week ($621k a year, 34%)**, cuts six routes and three tractors on the busiest day, and fills trailers to 90%. The catch is that 83 of 141 stores get a new delivery day, so it needs a store communication plan and probably a phased rollout by town.

Stop-by-stop plans are in `output/route_plans.csv` and the summary in [docs/results.md](docs/results.md).

## Run it

```bash
pip install -r requirements.txt
python generator/generate_data.py   # data/
python analysis/run_routing.py      # output/ and docs/results.md
python analysis/make_charts.py      # images/
pytest
```

The whole run takes about two seconds.

## Repository layout

```
generator/   synthetic stores and today's routes (seed 1618)
routing/     cost model, savings + 2-opt + relocate solver, day assignment
analysis/    plan comparison and charts
data/        stores, DC, current routes
output/      route plans and summary
docs/        results
tests/       unit tests, including a check that every plan serves every store once within limits
```

## Notes

- All stores, towns and numbers are synthetic, and distances are on a flat grid, not real roads.
- Each store gets one delivery a week with no time windows. Store receiving windows, two-delivery stores and driver start times would be the next constraints to add.
- The heuristics find good plans quickly but do not prove they are optimal. A solver such as OR-Tools could be used to measure the remaining gap.

## License

MIT
