# 0010: Robustness of the longer window to the choice of comparison zones

Date: 2026-12-08. Status: accepted.

This record does not change [ADR 0009](0009-deviation-longer-window.md) or the plan. It
adds a check that was not in either.

## Context

Part 3's headline compares trips into the toll zone with trips into 83 comparison
zones. The headline was fixed before this check. A reader can fairly ask whether one
group of comparison zones, or one single zone, produces it.

## Decision

`nrc robustness` reruns the headline estimate with the same windows, the same [bootstrap](../glossary.md#bootstrap)
rounds and the same seed, on four comparison groups: all zones (a repeat of the
headline), Manhattan zones only, Brooklyn zones only, and all zones without the five
with the most trips in 2024. It then drops one toll-zone zone at a time and one
comparison zone at a time, and reports the lowest and highest point estimates.

Nothing here decides a result. The wording for the headline stays as ADR 0009 sets it.

## Consequences

- The checks were chosen after the headline was known. The README and
  `docs/whats_weak.md` say so.
- The one-zone-out runs have no intervals. They show how far the point estimate moves.
- All runs share the one earlier pair of years, so they say nothing about whether the
  season gap repeats each year.
- The first row must match `reports/extended.json`. A test checks that.
