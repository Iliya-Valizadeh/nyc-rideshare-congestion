"""Robustness of the Part 3 headline on the synthetic panel with a known 10% effect."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from test_extended import EFFECT, N_CONTROL, N_TREATED, make_cube

from nyc_rideshare_congestion import params
from nyc_rideshare_congestion.analysis import bootstrap as bs
from nyc_rideshare_congestion.analysis import extended, robustness
from nyc_rideshare_congestion.analysis.zones import ZoneGroups


@pytest.fixture(scope="module")
def p() -> dict[str, Any]:
    plan = params.load_params()
    plan["bootstrap"]["rounds"] = 200
    return plan


def make_groups() -> ZoneGroups:
    treated = tuple(range(1, N_TREATED + 1))
    control = tuple(range(N_TREATED + 1, N_TREATED + N_CONTROL + 1))
    return ZoneGroups(
        treated=treated,
        control_manhattan=control[:4],
        control_brooklyn=control[4:],
        buffer=(),
        island=(),
        excluded_pickup=(),
        side_a=(),
        side_b=(),
    )


@pytest.fixture(scope="module")
def result(p: dict[str, Any]) -> dict[str, Any]:
    return robustness.run_robustness(make_cube(), p, make_groups())


def test_all_zones_row_matches_the_headline(p: dict[str, Any]) -> None:
    cube = make_cube()
    b = p["bootstrap"]
    weights = bs.zone_weights(N_TREATED, N_CONTROL, int(b["rounds"]), int(b["seed"]))
    headline = extended.run_extended(cube, p, weights)["triple_difference"][extended.PRIMARY]
    row = robustness.run_robustness(cube, p, make_groups())["comparison_groups"][
        "all_comparison_zones"
    ]
    assert row["percent"] == pytest.approx(headline["as_percent"], abs=1e-12)
    assert row["interval_zone_percent"] == pytest.approx(headline["interval_zone_as_percent"])
    assert row["interval_week_percent"] == pytest.approx(headline["interval_week_as_percent"])


def test_every_comparison_group_finds_the_effect(result: dict[str, Any]) -> None:
    for row in result["comparison_groups"].values():
        assert row["percent"] == pytest.approx(EFFECT, abs=0.01)


def test_groups_have_the_right_zone_counts(result: dict[str, Any]) -> None:
    g = result["comparison_groups"]
    assert g["manhattan_comparison_zones_only"]["control_zones"] == 4
    assert g["brooklyn_comparison_zones_only"]["control_zones"] == 4
    assert g["without_the_five_busiest_comparison_zones"]["control_zones"] == N_CONTROL - 5
    assert len(g["without_the_five_busiest_comparison_zones"]["dropped_zones"]) == 5
    assert all(r["treated_zones"] == N_TREATED for r in g.values())


def test_dropped_busiest_zones_are_the_busiest() -> None:
    cube = make_cube()
    before = cube.day_index(extended.days_of("before"))
    totals = cube.values[before].sum(axis=0)[:, 0]
    control_totals = {z: totals[i] for i, z in enumerate(cube.zones) if i >= cube.n_treated}
    expected = set(sorted(control_totals, key=lambda z: control_totals[z], reverse=True)[:5])
    assert robustness._largest_controls(cube, 5) == expected


def test_leave_one_out_brackets_the_effect(result: dict[str, Any]) -> None:
    for key, n in (
        ("leave_one_treated_zone_out", N_TREATED),
        ("leave_one_comparison_zone_out", N_CONTROL),
    ):
        row = result[key]
        assert row["zones_tried"] == n
        assert row["lowest_percent"] <= row["highest_percent"]
        assert row["lowest_percent"] == pytest.approx(EFFECT, abs=0.015)
        assert row["highest_percent"] == pytest.approx(EFFECT, abs=0.015)


def test_triple_point_matches_the_bootstrap_full_value(p: dict[str, Any]) -> None:
    cube = make_cube()
    point = robustness.triple_point(cube)
    row = robustness.triple_with_intervals(cube, p)
    assert float(np.expm1(point)) == pytest.approx(row["percent"], abs=1e-12)


def test_subcube_keeps_treated_zones_first() -> None:
    cube = make_cube()
    sub = robustness.subcube(cube, {1, 2, 9, 10})
    assert sub.zones == (1, 2, 9, 10)
    assert sub.n_treated == 2
    assert sub.values.shape == (len(cube.days), 4, cube.values.shape[2])


def test_a_planted_outlier_zone_shows_up_in_leave_one_out(p: dict[str, Any]) -> None:
    cube = make_cube()
    # One comparison zone falls by half in 2025: dropping it must move the estimate.
    from datetime import date

    after = np.array([d >= date(2025, 1, 5) for d in cube.days])
    cube.values[after, N_TREATED, :] *= 0.5
    out = robustness.run_robustness(cube, p, make_groups())
    loo = out["leave_one_comparison_zone_out"]
    assert (
        loo["highest_when_dropped"] == N_TREATED + 1 or loo["lowest_when_dropped"] == N_TREATED + 1
    )
    assert loo["highest_percent"] - loo["lowest_percent"] > 0.01
