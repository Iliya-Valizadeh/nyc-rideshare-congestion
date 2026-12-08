"""Does the Part 3 triple difference hold up when the comparison group changes?

The headline in reports/extended.json uses all 83 comparison zones. This module reruns
the same estimate (same windows, same bootstraps, same seed) on other comparison
groups, and drops one zone at a time. It changes nothing in the headline and adds no
new rule to the plan: it only shows how far the answer moves. Output goes to
reports/extended_robustness.json.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from . import bootstrap as bs
from .extended import (
    PRIMARY,
    days_of,
    pair_draws,
    triple_difference,
    window_draws,
)
from .outcomes import BY_NAME, did, group_value
from .panel import Cube
from .prechecks import _split, zone_period_sums
from .zones import ZoneGroups

TOP_CONTROLS_DROPPED = 5


def subcube(cube: Cube, keep: set[int]) -> Cube:
    """The cube with only the zones in keep. Treated zones stay first."""
    idx = [i for i, z in enumerate(cube.zones) if z in keep]
    n_treated = sum(1 for i in idx if i < cube.n_treated)
    return Cube(
        days=cube.days,
        zones=tuple(cube.zones[i] for i in idx),
        n_treated=n_treated,
        values=cube.values[:, idx, :],
    )


def _windows() -> list[list[Any]]:
    return [days_of("placebo_before"), days_of("before"), days_of("after")]


def triple_point(cube: Cube) -> float:
    """The primary triple difference, log points, from the full data only."""
    windows = _windows()
    periods = [cube.day_index(days) for days in windows]
    t_sum, c_sum = _split(cube, zone_period_sums(cube, periods))
    n = np.array([len(days) for days in windows], dtype=float)
    o = BY_NAME[PRIMARY]
    tv, cv = group_value(o, t_sum, n), group_value(o, c_sum, n)
    main = did(o, tv[1], tv[2], cv[1], cv[2])
    placebo = did(o, tv[0], tv[1], cv[0], cv[1])
    return float(np.log1p(main) - np.log1p(placebo))


def triple_with_intervals(cube: Cube, p: dict[str, Any]) -> dict[str, Any]:
    """The primary triple difference with both bootstrap intervals, as percents."""
    b = p["bootstrap"]
    n_control = len(cube.zones) - cube.n_treated
    weights = bs.zone_weights(cube.n_treated, n_control, int(b["rounds"]), int(b["seed"]))
    sums = window_draws(cube, p, weights, _windows())
    row = triple_difference(
        pair_draws(sums, 1, 2), pair_draws(sums, 0, 1), float(b["interval_level"])
    )
    r = row[PRIMARY]
    return {
        "treated_zones": cube.n_treated,
        "control_zones": n_control,
        "percent": r["as_percent"],
        "interval_zone_percent": r["interval_zone_as_percent"],
        "interval_week_percent": r["interval_week_as_percent"],
    }


def _extremes(effects: dict[int, float]) -> dict[str, Any]:
    """Lowest and highest value when each zone is dropped, with the zone that did it."""
    low = min(effects, key=lambda z: effects[z])
    high = max(effects, key=lambda z: effects[z])
    return {
        "zones_tried": len(effects),
        "lowest_percent": float(np.expm1(effects[low])),
        "lowest_when_dropped": low,
        "highest_percent": float(np.expm1(effects[high])),
        "highest_when_dropped": high,
    }


def _largest_controls(cube: Cube, n: int) -> set[int]:
    """The n comparison zones with the most trips in the before window."""
    totals = cube.values[cube.day_index(days_of("before"))].sum(axis=0)[:, 0]
    control = range(cube.n_treated, len(cube.zones))
    ranked = sorted(control, key=lambda i: totals[i], reverse=True)[:n]
    return {cube.zones[i] for i in ranked}


def run_robustness(cube: Cube, p: dict[str, Any], groups: ZoneGroups) -> dict[str, Any]:
    """Other comparison groups, then leave-one-zone-out, for the primary outcome."""
    treated = set(cube.zones[: cube.n_treated])
    control = set(cube.zones[cube.n_treated :])
    big = _largest_controls(cube, TOP_CONTROLS_DROPPED)
    groups_tried = {
        "all_comparison_zones": control,
        "manhattan_comparison_zones_only": control & set(groups.control_manhattan),
        "brooklyn_comparison_zones_only": control & set(groups.control_brooklyn),
        "without_the_five_busiest_comparison_zones": control - big,
    }
    variants: dict[str, Any] = {}
    for name, keep in groups_tried.items():
        row = triple_with_intervals(subcube(cube, treated | keep), p)
        if name.startswith("without"):
            row["dropped_zones"] = sorted(big)
        variants[name] = row
    drop_treated = {
        z: triple_point(subcube(cube, (treated | control) - {z})) for z in sorted(treated)
    }
    drop_control = {
        z: triple_point(subcube(cube, (treated | control) - {z})) for z in sorted(control)
    }
    return {
        "adr": "docs/decisions/0009-deviation-longer-window.md",
        "label": "robustness of the amendment's headline, not a new test",
        "primary_outcome": PRIMARY,
        "comparison_groups": variants,
        "leave_one_treated_zone_out": _extremes(drop_treated),
        "leave_one_comparison_zone_out": _extremes(drop_control),
        "bootstrap": {
            "rounds": int(p["bootstrap"]["rounds"]),
            "seed": int(p["bootstrap"]["seed"]),
            "interval_level": float(p["bootstrap"]["interval_level"]),
        },
    }
