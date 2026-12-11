"""Charts for the README. Run after run_routing.py."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, IMG = ROOT / "output", ROOT / "images"
INK, INK2, GRID, GRAY, BLUE = "#191919", "#666666", "#e6e6e6", "#9c9c9c", "#257de0"
DAY_COLORS = {"Mon": "#257de0", "Tue": "#f47230", "Wed": "#00b894", "Thu": "#f2a600", "Fri": "#ee7fac"}
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})


def route_map() -> None:
    stores = pd.read_csv(ROOT / "data/stores.csv").set_index("store_id")
    plans = pd.read_csv(OUT / "route_plans.csv")
    summary = pd.read_csv(OUT / "plan_summary.csv").set_index("plan")
    names = ["Current", "B: re-route and re-balance days"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6), sharex=True, sharey=True)
    for ax, name in zip(axes, names):
        p = plans[plans.plan == name]
        for _, r in p.groupby("route_id"):
            r = r.sort_values("stop_seq")
            xs = [0, *stores.loc[r.store_id, "x_mi"], 0]
            ys = [0, *stores.loc[r.store_id, "y_mi"], 0]
            ax.plot(xs, ys, color=DAY_COLORS[r.day.iloc[0]], lw=1.4, alpha=0.9)
        ax.scatter(stores.x_mi, stores.y_mi, s=14, color="white", edgecolor=INK, lw=0.8, zorder=3)
        ax.scatter([0], [0], s=110, marker="s", color=INK, zorder=4)
        s = summary.loc[name]
        title = "Today" if name == "Current" else "Re-routed with re-balanced days"
        ax.set_title(f"{title}\n{int(s.routes_per_week)} routes, {s.miles_per_week:,.0f} miles a week", loc="left", color=INK)
        ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
    axes[0].annotate("DC", (0, 0), xytext=(9, -16), textcoords="offset points", color=INK)
    handles = [plt.Line2D([], [], color=c, lw=2, label=d) for d, c in DAY_COLORS.items()]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, title="Delivery day", title_fontsize=9)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(IMG / "route_maps.png", dpi=150)
    plt.close(fig)


def cost_chart() -> None:
    s = pd.read_csv(OUT / "plan_summary.csv")
    labels = ["Today", "Re-route,\nkeep days", "Re-route,\nre-balance days"]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    colors = [GRAY, BLUE, BLUE]
    bars = ax.bar(labels, s.cost_per_week / 1000, color=colors, width=0.55)
    for b, (_, r) in zip(bars, s.iterrows()):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5,
                f"${r.cost_per_week / 1000:.1f}k\n{int(r.tractors_needed)} tractors", ha="center", va="bottom", color=INK)
    ax.set_ylabel("Cost per week ($k)")
    ax.set_ylim(0, s.cost_per_week.max() / 1000 * 1.3)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    save = 1 - s.cost_per_week.iloc[2] / s.cost_per_week.iloc[0]
    ax.set_title(f"Letting delivery days move cuts weekly cost by {save:.0%}", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(IMG / "weekly_cost.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    route_map(); cost_chart()
    print("charts written")
