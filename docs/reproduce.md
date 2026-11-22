# Reproducing the study

Commands, crawler options and file layout. How and why the data was collected this way:
[methodology.md](methodology.md).

Requirements: Node.js 18+, Python 3.10+. Raw data and screenshots are not part of this repository.

## Crawler

```bash
npm install
npx playwright install chromium
pip install -r requirements.txt
bash scripts/update_lists.sh  # download third-party tracker lists

node crawler/crawl.mjs --mock --out data/raw/mock --window 10      # offline self-test (~2 min)
node crawler/crawl.mjs --sites sample/sites_pilot.csv --out data/raw/pilot_v1 --workers 2
node crawler/reclassify.mjs data/raw/pilot_v1   # re-apply classification after list changes, no new crawl
python3 scripts/analyze.py data/raw/pilot_v1    # writes data/raw/pilot_v1/pilot_report.md
```

Useful crawler options:

| Option | Effect |
|---|---|
| `--repeats 3` | visit every site and state several times |
| `--modes accept` | only selected states |
| `--retry-failed` | re-run visits with errors or bot protection |
| `--fresh` | re-run visits that already exist (the analysis keeps the latest) |
| `--headed` | visible browser |
| `--real-browser` | regular Google Chrome without the automation flag (main dataset) |
| `--shard 1/4 --machine mac1` | split the sample between machines |
| `--heap-limit 3000` | memory guard: stop the heaviest page above this heap size (MB) |
| `--window 30` | observation window in seconds |
| `--restart-every 6` | restart the browser every N visits (limits memory) |
| `--pause 3` | pause between visits, in seconds |

A run can be stopped and restarted: finished visits are skipped.

### Output files

| File | Content |
|---|---|
| `visits.jsonl` | one row per visit: banner, consent method and verification, flags, cookies, script time |
| `requests.jsonl` | one row per request: start time, phase (`pre` / `window` / `after`), size, category, owner |
| `summary_by_visit.csv` | metrics per visit |
| `review_domains.csv` | third-party domains classified as `other`, for manual review |
| `review_tracking.csv` | top domains classified as tracking, to catch false positives |
| `screens/` | screenshots per visit |
| `pilot_report.md` | report |

## Main dataset: real-browser crawl

The main dataset is crawled with `--real-browser`: installed Google Chrome in a visible window, without the
automation flag (`--disable-blink-features=AutomationControlled`, no `--enable-automation`), so pages are seen as
a regular user sees them. Everything else (consent clicks, verification, observation window) is identical to the
default mode.

- Sites that blocked the crawler with bot protection in the first crawl are excluded
  (`scripts/make_real_browser_list.py`): the mode is meant to see pages as a regular user does, not to get past
  protection set up against bots.
- Ads may be served to the crawler in this mode; it never clicks ads and visits every page once per consent mode.
- Before a crawl, every machine is checked on the same reference sites (`sample/archive/sites_real_check.csv`).
- The network must not filter ads (see [methodology.md](methodology.md), section 3).

```bash
python scripts/make_real_browser_list.py data/raw/study_merged          # -> sample/sites_real_browser.csv
node crawler/crawl.mjs --sites sample/sites_real_browser.csv --out data/raw/real_mac1 --real-browser --shard 1/4 --machine mac1
python scripts/merge_results.py data/raw/real_final data/raw/real_mac1 data/raw/real_mac2 data/raw/real_win1 data/raw/real_win2
python load/load_raw.py data/raw/real_final --dataset real              # -> raw.real_visits, raw.real_requests (DuckDB and Neon; --target duckdb for local only)
python scripts/dbt.py build                                              # marts use var main_dataset (default: real)
```

Whether the automation flag itself changes what ad systems serve was not measured: the earlier automated crawl
is not comparable because of the ad blocker, so `mart_dataset_comparison` is disabled.

## Loading and dbt

```bash
pip install -r requirements.txt
python scripts/build_seeds.py --sites sample/sites_study.csv sample/sites_boost.csv   # lists/ + sample -> dbt/seeds/
python load/load_raw.py data/raw/study_merged            # JSONL -> raw tables in DuckDB and PostgreSQL
python scripts/dbt.py build                              # DuckDB target
python scripts/dbt.py build --target neon                # PostgreSQL on Neon
```

`load_raw.py --target duckdb|postgres|both` loads one engine or both. The PostgreSQL connection comes from `NEON_URL` in `.env` (never committed):

```
NEON_URL=postgresql://user:password@host/neondb?sslmode=require
```

`scripts/dbt.py` passes this connection to dbt and logs run times to `data/warehouse/dbt_log.csv`; the loader logs to `data/warehouse/load_log.csv`. Both feed the DuckDB vs PostgreSQL comparison ([duckdb_vs_postgres.md](duckdb_vs_postgres.md)). Model details: [dbt/README.md](../dbt/README.md).

Statistics (paired tests between consent states, bootstrap intervals for group medians, bounds for the
memory-aborted Accept visits) are in [notebooks/statistics.ipynb](../notebooks/statistics.ipynb); it reads the DuckDB
warehouse and writes `docs/figures/medians_bootstrap_ci.png`. `scripts/results_numbers.py` prints every number in
[results_numbers.md](results_numbers.md).

## Promise vs reality: consent partners

Consent banners state how many partners the user consents to. After a verified "Accept all" the crawler asks
the page's IAB TCF v2 API (`__tcfapi('getTCData')`) for the vendor consents of that choice, plus non-IAB
vendors from Google's Additional Consent string, and also reads the number stated in the banner text
("wir und unsere 185 Partner"). These are compared with the tracking companies actually observed after
"Accept all" (`dbt/models/marts/mart_promise_vs_reality.sql`).

This uses a separate crawl in mode `accept`, loaded into its own table so the main study stays unchanged:

```bash
node crawler/crawl.mjs --sites sample/sites_study.csv,sample/sites_boost.csv --out data/raw/tcf_mac1 --modes accept --shard 1/4 --machine mac1
python scripts/merge_results.py data/raw/tcf_merged data/raw/tcf_mac1 data/raw/tcf_mac2 data/raw/tcf_win1 data/raw/tcf_win2
python load/load_raw.py data/raw/tcf_merged --dataset tcf      # -> raw.tcf_visits
python scripts/dbt.py build
```

Observed companies are a lower bound of who receives data: server-side sharing is not visible from the browser.

## Manual measurements of bot-protected sites

Sites that block automated browsers are not crawled. For ten well-known ones, a person visited the home page in
a normal Chrome (incognito, German VPN, no ad blocking) and recorded the network log in DevTools:

1. DevTools → Network, "Preserve log" and "Disable cache" on, then open the site.
2. About 5 seconds after the page opened, run `fetch('https://example.com/?wos_t0')` in the Console (marks time 0),
   then immediately click "Accept all" (mode `accept`) or do nothing (mode `none`).
3. Wait 30 seconds, scrolling down a few times, then export the log (Export HAR, sanitized) as
   `<domain>_<mode>.har`.

```bash
node crawler/har_import.mjs --hars data/manual_hars --out data/raw/manual    # same classification as the crawler
python load/load_raw.py data/raw/manual --dataset manual                    # -> raw.manual_visits, raw.manual_requests
python scripts/dbt.py build                                                 # -> marts.mart_manual_sites
```

These visits follow a different procedure (manual click and timing), so they are shown separately
(`mart_manual_sites`) and never pooled into the group medians.
