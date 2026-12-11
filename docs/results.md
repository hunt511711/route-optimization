# Routing results (synthetic data)

141 stores, one delivery a week each, from one DC. Trailer 3,400 cubic feet, 11-hour duty limit, $2.10 a mile, $34 a driver hour, $95 per route dispatched.

| plan                            |   routes_per_week |   tractors_needed |   miles_per_week |   driver_hours_per_week |   cost_per_week |   stops_per_route |   avg_trailer_fill |   stores_changing_day |
|:--------------------------------|------------------:|------------------:|-----------------:|------------------------:|----------------:|------------------:|-------------------:|----------------------:|
| Current                         |                35 |                 9 |             9545 |                   336   |           34794 |              4.03 |              0.745 |                     0 |
| A: re-route, keep days          |                35 |                 9 |             8350 |                   309.4 |           31380 |              4.03 |              0.745 |                     0 |
| B: re-route and re-balance days |                29 |                 6 |             5561 |                   247.5 |           22847 |              4.86 |              0.899 |                    83 |

- **A: re-route, keep days** saves **$3,414 a week ($177,528 a year, 10%)**, 1,195 miles a week, and needs 9 tractors on the busiest day instead of 9. 0 stores change delivery day.
- **B: re-route and re-balance days** saves **$11,947 a week ($621,244 a year, 34%)**, 3,984 miles a week, and needs 6 tractors on the busiest day instead of 9. 83 stores change delivery day.
