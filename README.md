# nyc-rideshare-congestion

Did New York's congestion toll change Uber and Lyft trips into lower Manhattan? A tested pipeline over the TLC trip data, and a study planned before any results.

## In plain words

The question: on January 5, 2025, New York started charging a toll to drive into
lower Manhattan. Did Uber and Lyft trips into that area change, compared with trips
into other zones?

<!-- headline-finding:start. Replace this paragraph with the Part 2 estimate, its interval and the zones it is compared with, once the analysis has run. Each number needs a CLAIMS.md row. -->
What I found: compared with the year before, trips into the toll zone fell 6.7% more
than trips into the comparison zones in 2025. But in 2024, with no toll, the same
comparison already showed a 5.4% fall. Trips into the zone had been slipping for a
while. Once that earlier slide is taken out, what is left is a 1.4% fall, with a 95%
interval from 2.7% lower to 0.2% higher. The data rule out a change larger than 3% in
either direction. They cannot tell a small fall from no change at all.
<!-- headline-finding:end -->

| Trips into the toll zone against the comparison zones | Change | 95% interval |
|---|---|---|
| 2025 against 2024 (first toll year) | 6.7% lower | 7.8% to 5.6% lower |
| 2024 against 2023 (no toll, the check) | 5.4% lower | 6.4% to 4.5% lower |
| Headline: the first gap minus the second | 1.4% lower | 2.7% lower to 0.2% higher |

![Monthly change in trips into the toll zone against the comparison zones, each month against the same month a year earlier](docs/img/event_study_monthly.png)

## Try it

You need [uv](https://docs.astral.sh/uv/). The demo downloads nothing and needs no keys.

```bash
make setup     # or: uv sync
make demo      # or: uv run nrc demo
make test      # or: uv run pytest
```

The demo runs on a small synthetic sample and finishes in seconds. It writes a fake
zone list and two fake months of trips into a temporary folder. Then it runs the real
pipeline commands on them and deletes the folder. The fake rows are random with a
fixed seed. They are not real trips and say nothing about NYC. The numbers in
[Result](#result) do not come from the demo. They come from the real TLC files,
loaded with `nrc load --all` (see [Run it on the real data](#run-it-on-the-real-data)).
A shortened run looks like this:

```text
DEMO ON A SMALL SYNTHETIC SAMPLE: two made-up months with a fixed seed, not real trips.
It downloads nothing and finishes in seconds.
The numbers in the README come from the real TLC files, loaded with `nrc download --all` and `nrc load --all`.
This demo's counts say nothing about NYC.

== Validate, quarantine and load: nrc load --all
loaded 2024-12: kept 1563, quarantined 8 (NULL_REQUIRED 1, PICKUP_OUTSIDE_MONTH 1, UNKNOWN_ZONE 1, NEGATIVE_FARE 1, NEGATIVE_DISTANCE 1, IMPOSSIBLE_DURATION 1, DUPLICATE_TRIP 2), other platform 3, fact rows 1562
loaded 2025-01: kept 1563, quarantined 8 (...), other platform 3, fact rows 1562

== Load again: both months skip, no rows added: nrc load --all
skip 2024-12: already loaded
skip 2025-01: already loaded

== Check the loaded months: nrc check --from 2024-12 --through 2025-01
check passed: 2 months, 2024-12 to 2025-01

== Check one month past the data: this should fail: nrc check --from 2024-12 --through 2025-02
FAIL freshness 2025-02: 0 loaded rows in load_log, expected 1
FAIL freshness 2025-02: newest fact day 20250131 is not in the last month 2025-02
check failed: 2 problems in 2024-12 to 2025-02
```

`make` may not be installed on Windows. Each target is one `uv run` command, listed
in the [Makefile](Makefile).

To run the pipeline on the real data instead, see [Run it on the real data](#run-it-on-the-real-data).

## Result

The project has three parts. Part 1, the pipeline, has loaded all 45 monthly
files, from January 2023 to September 2026. Part 2 is the congestion pricing study as
first planned, over one fall and winter. Part 3 repeats it over whole years, as a dated
amendment to the plan. Each plan was committed before its outcomes were computed.

### Part 1: where every trip row went

The table comes from `reports/load_summary.json`, written by `uv run nrc summary`. It
adds up all 45 months.

| Step | Rows |
|---|---|
| Rows in the downloaded files | 904,724,544 |
| Rows from other platforms (not Uber or Lyft), counted and left out | 0 |
| Rows kept | 904,515,562 |
| Rows quarantined | 208,982 |
| Rows in the fact table | 407,762,234 |

Kept rows plus quarantined rows equal the rows in the files, and the `nrc check`
command tests that sum for every month. The quarantined rows are 0.0231% of all
rows. Each one has a reason code. A row that breaks more than one rule gets the code
of the first rule it breaks, in this order:

| Order | Reason code | What is wrong with the row | Rows |
|---|---|---|---|
| 1 | `NULL_REQUIRED` | A column the fact table needs is empty | 0 |
| 2 | `PICKUP_OUTSIDE_MONTH` | The pickup time is not in the file's month | 0 |
| 3 | `UNKNOWN_ZONE` | The pickup or drop-off zone is not in the TLC zone list | 0 |
| 4 | `NEGATIVE_FARE` | A fare or fee column is below zero | 167,982 |
| 5 | `NEGATIVE_DISTANCE` | The trip distance is below zero | 0 |
| 6 | `IMPOSSIBLE_DURATION` | The trip time is zero or less, the drop-off is not after the pickup, or a length is over six hours | 36,943 |
| 7 | `DUPLICATE_TRIP` | An exact copy of an earlier row in the same file that passed rules 1 to 6 | 4,057 |

The fact table has fewer than half as many rows as there are kept trips. That is by
design. Its grain (what one row stands for) is one row per pickup date, pickup hour,
platform, pickup zone and drop-off zone. All kept trips that share those five values
are added up into one row, with a trip count, total miles, total time and total
fares. The five columns are the table's primary key in
[sql/schema/05_fact_trip_hourly.sql](sql/schema/05_fact_trip_hourly.sql), so the
database refuses a second row for the same cell.

### Part 2: the congestion pricing study

On January 5, 2025, New York started charging a toll to drive into the busiest part
of Manhattan, the Central Business District. The study asks whether Lyft and Uber
trips into that zone changed, compared with trips elsewhere in the city. The method,
the checks and the stop rules are fixed in [docs/eval_plan.md](docs/eval_plan.md). The
method is a [difference-in-differences](docs/glossary.md#difference-in-differences)
with a [cluster bootstrap](docs/glossary.md#cluster-bootstrap) by zone: 2,000 rounds
with the seed 20250105. Each interval below is the wider of the plan's two intervals.
The commands are `nrc panel`, `nrc prechecks` and `nrc estimate`, then `make eval`.

<!-- headline-result:start. Fill from the Part 2 analysis output. Each number needs a CLAIMS.md row. Use the wording the "What the memo may say" table in docs/eval_plan.md allows. -->
- Plain estimate. Uber and Lyft trips per day into the zone changed 7.8% more than
  trips into the comparison zones: 7.8% lower, with a 95% interval of 10.3% to 4.6%
  lower. This number mixes the toll with the season, so it is not the headline.
- Check one year earlier ([placebo test](docs/glossary.md#placebo-test)). The same
  comparison from fall 2023 to winter 2024, with no toll, gives 7.9% lower (interval
  10.6% to 4.6% lower). The check fails, so the plan says to lead with the next line.
- Headline ([triple difference](docs/glossary.md#triple-difference)): this year's
  change minus last year's, on the log scale, where a value times one hundred is close to a percent. It is 0.0007
  log points, with an interval of 0.0476 lower to 0.0431 higher. This is consistent with
  no change beyond the usual season. The result is not clear. The data cannot rule
  out a change of up to the interval's ends.
- Pre-trend check ([parallel trends](docs/glossary.md#parallel-trends)): passes. The
  gap between the groups drifted 0.0139 log points over three months, under the plan's
  line of 0.015. It passes by a small margin.
- Stop rules: all pass. Flags: none. After the start, 98.3% of trips into the zone
  paid the toll, $1.47 per trip on average. Only 0.6% of the comparison trips paid it.
- Compared with: drop-offs in 22 other Manhattan zones and 61 Brooklyn zones, for
  trips that start outside the toll zone. The window has 79 days before and 84 days
  after, with holidays left out.
- Secondary outcomes (fares, trip time, the Lyft share, each platform alone) are in
  `reports/estimate.json`. Each one fails at least one of the two checks, so none of
  them is a finding.

![Weekly gap between trips into the toll zone and trips into the comparison zones, this winter and one year earlier](docs/img/event_study_weekly.png)

The two lines move together after week 0, so the drop at the start of the year
happened in the year with no toll as well.
<!-- headline-result:end -->

### Part 3: whole years, a dated amendment

Part 2's window was short, and its check one year earlier failed. So, before loading
any month after March 2025, I added a dated amendment,
[ADR 0009](docs/decisions/0009-deviation-longer-window.md). It compares full years:
2025, the first year with the toll, against 2024, and runs the same check on 2024
against 2023. Days are drawn in matching seven-day blocks, so a winter week is always
set against a winter week. Intervals come from 2,000 bootstrap rounds by zone and by
week, and each one below is the wider of the two. The command is `nrc extended`, which
writes `reports/extended.json`.

<!-- headline-result-longer:start -->
- 2025 against 2024: trips per day into the zone fell 6.7% more than trips into the
  comparison zones (interval 7.8% to 5.6% lower).
- The same check a year earlier, 2024 against 2023, with no toll in either year:
  5.4% lower (interval 6.4% to 4.5% lower). The check fails, so the plan leads with
  the next line.
- Headline, the [triple difference](docs/glossary.md#triple-difference): 1.4% lower,
  with an interval from 2.7% lower to 0.2% higher. The plan's smallest effect of
  interest is 3%. The interval holds zero and stays inside that line, so the plan's
  wording applies: no change larger than 3% in either direction.
- Exploratory, not a test: 2026 against 2025, when both years have the toll, gives
  10.9% lower (interval 12.8% to 9.2% lower). The zone kept slipping after the toll's
  first year.
- Stop rules, run again on all 45 months: all pass.
- Secondary outcomes (fares, trip time, the Lyft share, each platform alone) are in
  `reports/extended.json`. Their checks a year earlier fail too, so none is a finding.

What to notice in the chart at the top: the grey points, from 2024, sit close to the 5.4% fall from the check a
year earlier, although neither year had the toll. The orange points, the first toll
year, sit only a little lower. The fall in early 2026 came when both years had the
toll, so the toll's start does not explain it.
<!-- headline-result-longer:end -->

#### Does the headline hold with other comparison zones?

The headline uses all 83 comparison zones. `nrc robustness` reruns it with the same
windows, bootstrap rounds and seed on other comparison groups. The first row repeats
the headline exactly. Intervals are the wider of the two, which is the one that draws
zones. The command writes `reports/extended_robustness.json`.

<!-- robustness:start -->
| Comparison zones used | Zones | Triple difference | 95% interval |
|---|---|---|---|
| All (the headline) | 83 | 1.4% lower | 2.7% lower to 0.2% higher |
| Manhattan only | 22 | 0.9% lower | 2.5% lower to 0.8% higher |
| Brooklyn only | 61 | 1.5% lower | 3.0% lower to 0.1% higher |
| Without the five busiest | 78 | 1.1% lower | 2.5% lower to 0.5% higher |

Dropping one toll-zone drop-off zone at a time moves the estimate between 1.1% and
1.7% lower. Dropping one comparison zone at a time moves it between 1.3% and 1.5% lower.
No single zone drives the result. All four intervals hold zero. The Brooklyn-only
interval reaches the plan's 3% line, so that group alone could not rule out a 3% fall.
<!-- robustness:end -->

## How I worked

- Evaluation plan, written before any results: [docs/eval_plan.md](docs/eval_plan.md),
  added in commit `c5922fd14e2cb0f6f38eccf1c0ee79415dfbcb11`. Any later change to the
  plan needs its own decision record named `NNNN-deviation-*.md`.
- Decision records: [docs/decisions/](docs/decisions/). They cover the data sources,
  the choice of DuckDB, the data model, the load and quality rules, and the index test.
  [ADR 0008](docs/decisions/0008-analysis-details.md) records how the analysis code
  reads the few points the plan leaves open. It was committed before the estimate ran.
  One deviation: [ADR 0009](docs/decisions/0009-deviation-longer-window.md), the longer
  window. It was written after Part 2's result was known and before any new month was
  loaded.
- Error analysis: not yet. It comes with the memo, the next step.
- How ready it is for production, scored against Breck et al.'s checklist:
  [docs/ml_test_score.md](docs/ml_test_score.md).

## How it works

```mermaid
flowchart LR
    A["TLC monthly Parquet files<br/>and taxi zone lookup"] -->|"nrc download<br/>hash and log"| B["data/raw/<br/>(not in git)"]
    B -->|"nrc init"| D["dim_date, dim_zone,<br/>dim_platform"]
    B -->|"nrc load<br/>7 rules, in order"| V{"row passes<br/>every rule?"}
    V -->|"no"| Q["quarantine_trip<br/>row + reason code"]
    V -->|"yes"| F["fact_trip_hourly<br/>summed by date, hour,<br/>platform, zones"]
    D --- F
    F -->|"nrc transform"| T["tf_hourly_demand<br/>tf_platform_share<br/>tf_fare_per_mile_by_zone"]
    F -->|"nrc check"| K["pass, or exit 1<br/>with the reason"]
    F -->|"nrc summary"| R["reports/load_summary.json"]
```

1. `nrc download` fetches one monthly file at a time from the TLC. It records each
   file's SHA-256 hash and size in `load_log`, and skips a file it already has.
2. `nrc load` reads one month at a time in DuckDB, with a memory cap of 2 GB and spill
   space on disk. Each row passes seven rules in a fixed order. A row that fails one
   goes to `quarantine_trip` with its reason code.
3. Kept rows are summed into `fact_trip_hourly`. A month loads inside one transaction,
   so a crash leaves no half-loaded month. Loading the same file again adds nothing,
   because the load is [idempotent](docs/glossary.md#idempotent).
4. `nrc transform` builds three report tables with SQL CTEs and window functions, from
   the files in [sql/transforms/](sql/transforms/).
5. `nrc check` tests freshness, row counts and key integrity, and exits 1 with a clear
   message if anything is wrong. It runs when you call it, not on a timer.

### The star schema

The warehouse is a star schema: one fact table of counts and sums in the middle,
with small lookup tables (dimensions) around it.

```mermaid
erDiagram
    dim_date ||--o{ fact_trip_hourly : "date_key"
    dim_platform ||--o{ fact_trip_hourly : "platform_key"
    dim_zone ||--o{ fact_trip_hourly : "pu_zone_key"
    dim_zone ||--o{ fact_trip_hourly : "do_zone_key"
    load_log ||--o{ fact_trip_hourly : "load_id"
    load_log ||--o{ quarantine_trip : "load_id"

    fact_trip_hourly {
        INTEGER date_key PK
        TINYINT pickup_hour PK
        TINYINT platform_key PK
        SMALLINT pu_zone_key PK
        SMALLINT do_zone_key PK
        INTEGER trip_count
        DOUBLE trip_miles_sum
        BIGINT trip_time_sum_s
        DOUBLE base_fare_sum
        DOUBLE rider_price_sum
        DOUBLE cbd_fee_sum
        INTEGER cbd_fee_trip_count
        INTEGER load_id
    }
    dim_date {
        INTEGER date_key PK
        DATE full_date
        INTEGER month_key
        TINYINT iso_day_of_week
        BOOLEAN is_weekend
    }
    dim_platform {
        TINYINT platform_key PK
        VARCHAR license_num
        VARCHAR platform_name
    }
    dim_zone {
        SMALLINT zone_key PK
        VARCHAR borough
        VARCHAR zone_name
        VARCHAR service_zone
        BOOLEAN in_congestion_zone
    }
    load_log {
        INTEGER load_id PK
        VARCHAR file_name
        VARCHAR sha256
        VARCHAR source_month
        VARCHAR status
        BIGINT rows_in_file
        BIGINT rows_kept
        BIGINT rows_quarantined
    }
    quarantine_trip {
        INTEGER load_id
        BIGINT src_row
        VARCHAR reason_code
        VARCHAR reason_detail
    }
```

`dim_zone.in_congestion_zone` marks the 38 taxi zones on the MTA's list of zones
inside the congestion zone. The diagram shows the main columns only. The full
definitions are in [sql/schema/](sql/schema/) and
[ADR 0003](docs/decisions/0003-data-model.md).

### Run it on the real data

The size of each of the 45 monthly files is in `reports/load_log.json`. The download step refuses to start unless free
disk space is at least the file size plus 20%. The warehouse needs more space on top
of that.

```bash
uv run nrc download --all     # one file at a time; safe to stop and run again
uv run nrc init
uv run nrc load --all         # one month at a time; skips months already loaded
uv run nrc check
uv run nrc transform
uv run nrc summary            # rewrites reports/load_log.json and reports/load_summary.json
```

## What's weak

Ranked by how much each could change what the data says. The full list is in
[docs/whats_weak.md](docs/whats_weak.md).

1. In both windows the check one year earlier fails, so both headlines rest on a
   triple difference. It assumes the gap between the two groups would have moved the
   same way without the toll as it did a year earlier. The data hold only one earlier
   pair of years to test that.
2. The longer window was chosen after Part 2's result was known. It is a dated
   deviation, and Part 2 stays the primary result.
3. Part 3's headline uses the wider of its two intervals, the one that draws zones, and
   that interval holds zero. The narrower one, which draws whole weeks, sits just below
   zero.
4. The pre-trend check passes by a small margin: a drift of 0.0139 log points, against a
   line of 0.015. The slope's interval leaves out zero, so the two groups were already
   moving apart slowly.
5. The other comparison groups in the robustness table were picked after the headline
   was known, and they reuse the same single earlier pair of years. They test the
   choice of comparison zones, not the main assumption in item 1.
6. The interval that draws whole weeks is much wider than the one that draws zones.
   Shocks that hit every zone on the same days, such as weather, are a large part of
   the noise.
7. The rules catch only values that cannot be true, such as negative fares or a
   drop-off before the pickup. Values that are possible but strange, such as a very
   long trip with a normal fare, are kept.
8. The quarantine numbers describe the files as the TLC published them on the download
   dates in `reports/load_log.json`. If the TLC fixes a file later, a reload with
   `--backfill` is needed, and the numbers will change.
9. Everything runs on one laptop in DuckDB, with a memory cap of 2 GB. On the full
   fact table, building the timed index ran out of memory. The index was timed on a
   three-month slice instead, as [ADR 0007](docs/decisions/0007-transforms-check-and-index.md)
   records. Those timings are single-machine numbers.
10. The tables have no foreign key clauses, because DuckDB foreign keys block the
   reload deletes. `nrc check` tests every fact key against its dimension instead, but the database itself does
   not stop an orphan key.

## Data and terms of use

- Trip records: NYC Taxi and Limousine Commission (TLC), High Volume For-Hire Vehicle
  trip records, from the
  [TLC trip record data page](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
  `HV0003` is Uber and `HV0005` is Lyft, as the
  [TLC data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_hvfhs.pdf)
  says.
- Taxi zone lookup: also from the TLC trip record data page.
- Zones inside the congestion zone: the MTA dataset
  [MTA Central Business District Taxi Zones](https://data.ny.gov/d/yfdc-w5jh) on
  data.ny.gov.
- Terms: the TLC page gives no license and says that "TLC makes no representations as
  to the accuracy of these data." The
  [NYC.gov Terms of Use](https://www.nyc.gov/main/terms-of-use) apply. They say the
  content comes "as is" with no warranty. The MTA dataset lists no license.
- This repo does not republish trip rows. Raw files stay in the gitignored `data/raw/`
  folder. Only totals, tables and charts are committed. Tests and the demo use made-up
  rows only. Details are in [DATASHEET.md](DATASHEET.md) and
  [ADR 0001](docs/decisions/0001-data-sources.md).

## Docs

- Tutorial: [docs/tutorial.md](docs/tutorial.md)
- How-to guides: [docs/how-to/](docs/how-to/)
- Reference: [docs/reference.md](docs/reference.md)
- Explanation: [docs/explanation.md](docs/explanation.md)
- Glossary: [docs/glossary.md](docs/glossary.md)
- Datasheet: [DATASHEET.md](DATASHEET.md)
- Changes: [CHANGELOG.md](CHANGELOG.md)

## Repo map

<!-- repo-map:start -->
| Path | What it holds |
|---|---|
| `.github/` | CI workflows and GitHub settings |
| `CLAIMS.md` | Every number in the docs, with its source file and command |
| `data/` | Small data files, or scripts that download the data |
| `docs/` | Evaluation plan, decisions, glossary and the four kinds of docs |
| `Makefile` | One command for each step: setup, lint, test, eval, demo |
| `reports/` | Generated results, including metrics.json |
| `site/` | The static one-page site, built by `nrc site` and not published |
| `sql/` | Warehouse DDL (`schema/`), the load inserts (`load/`), the SQL transforms (`transforms/`) and the timed index (`index/`) |
| `src/` | The package code |
| `tests/` | Unit and data tests |
| `tools/` | Checks for claims, readability, writing style and links |
<!-- repo-map:end -->

## License

MIT. See [LICENSE](LICENSE).
