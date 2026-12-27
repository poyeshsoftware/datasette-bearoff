# Datasette Bearoff

Explore how a player's remaining checkers affect the time to finish a race. Four SQLite functions work on ordinary text columns in Datasette. A separate command builds a browsable, indexed database of all **54,263 nonempty home boards**. It contains synthetic positions and finish-time statistics, with no account data, match histories or network requests at query time.

A club coach can use the database to select exercises that look similar but play differently. A data analyst can use the same functions on an imported table, identify malformed rows and compare a sample against all layouts with the same pip count.

## A question with a surprising answer

Four checkers remain. Their combined distance is twelve pips. How often will they all come off within the next two turns?

| Counts from the one-point to the six-point | Mean turns | Finish by turn two | 90th percentile |
| --- | ---: | ---: | ---: |
| `1,0,1,2,0,0` | 2.3511 | 57.02% | 3 |
| `1,1,0,1,1,0` | 2.3516 | 59.72% | 3 |
| `2,0,0,0,2,0` | 2.6072 | 34.41% | 3 |

The first two layouts have nearly identical averages, yet the second has a better chance of finishing quickly. The last layout has the same distance and number of checkers as the first, but a much smaller probability of finishing in two turns. A deadline and an average answer different questions.

## Run it on a laptop

Use Python 3.10 or later in a virtual environment. Install the wheel from the release, then create a fresh database and open it with Datasette.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install https://github.com/poyeshsoftware/datasette-bearoff/releases/download/v0.1.0/datasette_bearoff-0.1.0-py3-none-any.whl
python -m datasette_bearoff races.db
datasette races.db
```

On Windows use `.venv\Scripts\activate` for activation. For an existing Datasette installation, run `datasette install` with the wheel path in the environment that serves the site and restart that instance. Check `datasette plugins` if a query reports an unknown function.

The database builder refuses to replace an existing file. Pick an unused path for each run. Its table, `positions`, contains a primary key `layout`, the count `remaining`, `pips`, `mean_turns`, `p90` and `by_three`. These materialized columns are readable in a plain SQLite client even without the plugin. For custom deadlines and percentiles, use the plugin in Datasette.

### Reproduce the comparison

Open the database's SQL editor and run `examples/compare.sql`.

```sql
select layout, remaining, pips, round(mean_turns, 4) as mean,
       p90, round(bo_finish_by(layout, 2), 4) as by_two
from positions
where pips = 12 and remaining = 4
order by mean_turns, layout;
```

You should see eleven rows. To choose another group, run `examples/gaps.sql`. Among groups containing at least five layouts, the largest spread in mean turns occurs at 50 pips with 15 checkers. There are 511 layouts in that group and the range is about 1.5512 turns. Try restricting the query to fewer than eight remaining checkers. Does the group with the largest spread change?

### Review your own observations

While playing [backgammon online](https://boardgammon.com/), record a position **before** rolling, after every remaining checker is in the home board. Use just the six counts from the player's perspective. Avoid copying names, IDs or chat. Save observations in a text column named `layout`, with a separate local row ID. A single position is enough to get started.

```sql
with sample(id, layout) as (
  values (1,'3,0,0,0,0,0'), (2,'0, 0, 0, 0, 0, 2'), (3,'2,0,1')
)
select id, layout, bo_pips(layout) as pips,
       round(bo_mean_turns(layout), 3) as average,
       round(100 * bo_finish_by(layout, 1), 2) as pct_next_turn,
       bo_quantile(layout, 0.95) as p95
from sample;
```

The first row has three checkers on the one-point. Doubles remove them all. A non-double leaves one, which comes off on the next turn. Expect 1.833 turns, a 16.67% chance of finishing immediately and a 95th percentile of two turns. The last row returns NULL measurements. Count those rows separately before calculating group means because SQL averages skip NULL.

## SQL reference

| Function | Result |
| --- | --- |
| `bo_pips(layout)` | Sum of point number times checker count, with the point nearest the exit numbered 1. |
| `bo_mean_turns(layout)` | Expected number of this player's turns to remove the remaining checkers. |
| `bo_finish_by(layout, n)` | Probability of finishing on or before turn n. Use an integer n ≥ 0. Zero returns 0. |
| `bo_quantile(layout, q)` | First turn whose cumulative probability reaches q. Supply 0 < q ≤ 1. At 1, return the last turn with recorded mass. |

A layout is a string up to 96 characters with six comma-separated decimal counts, each between 0 and 15 and totaling 1 through 15. Whitespace around counts is ignored. Extra fields, signs, leading zeroes, missing or completed positions, invalid probabilities and wrong parameter types give SQL NULL. If the checker count is smaller than fifteen, the rest are already off.

## Data provenance and limits

The packaged [Tempo Tables](https://github.com/poyeshsoftware/tempo-tables) distribution file uses one little-endian record per layout. The [generator and packing script](https://github.com/poyeshsoftware/tempo-tables/tree/main/tools) enumerate independent fair rolls and legal plays, including four moves for doubles. Each decision minimizes expected remaining turns, with ties broken by the smaller packed child key. Deadline probabilities use that fixed policy. A policy explicitly optimized for a deadline could give different results.

These are single-player finish times. A 70% chance to finish within three turns says nothing by itself about the opposing side's winning chance. Contact, doubling decisions, human errors and match scores are outside the model. The distribution uses binary64 arithmetic. Preserve full precision for filtering and round only in the final display.

The binary is loaded on first use of a distribution statistic and checked against its SHA-256 digest. The offset index is shared in the Python process. The most recent 1,024 calculated distributions are cached. `bo_pips` needs no file access. See `datasette_bearoff/TABLE-LICENSE.txt` for the data license.

## Check the build

From a source checkout, install with `python -m pip install -e ".[test]"` and run `python -m pytest -q`. The suite calls a real Datasette connection, checks a hand-computable distribution, rejects malformed input, builds the full database and verifies both sides of the 90th-percentile inequality for every row. It also checks that the builder refuses to overwrite a file. The code and data are MIT licensed.
