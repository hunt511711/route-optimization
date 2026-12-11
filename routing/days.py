"""Re-balance delivery days: route the whole week as one problem, then give each route a day."""
from __future__ import annotations

import math
from collections import Counter

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def assign_days(routes: list[list[int]], current_day: dict[int, str]) -> list[str]:
    """Give each route a weekday so trucks per day stay level, keeping most stores on their current day.

    Each route goes to the day most of its stores already have, unless that day is full;
    then to the least-used day. Bigger routes choose first.
    """
    cap = math.ceil(len(routes) / len(DAYS))
    used = Counter()
    days = [""] * len(routes)
    for i in sorted(range(len(routes)), key=lambda i: -len(routes[i])):
        votes = Counter(current_day[s] for s in routes[i])
        choice = next((d for d, _ in votes.most_common() if used[d] < cap), None)
        if choice is None:
            choice = min(DAYS, key=lambda d: used[d])
        days[i] = choice
        used[choice] += 1
    return days
