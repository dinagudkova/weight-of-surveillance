# The Weight of Surveillance

**How much of the German web is tracking, and what changes when you click "Accept" or "Reject"?**

This project measures how much of a web page's weight (requests, bytes, script time) comes from third-party tracking on popular German websites. Every site is visited in three states:

- `none`: no interaction with the cookie banner
- `accept`: "Accept all" clicked
- `reject`: "Reject all" clicked

> Status: final. 525 sites (CrUX top 1,000 for Germany plus a top-5,000 boost for government, health and finance), 507 with data, three consent states, crawled in a regular Chrome.

## Tableau story

**[The Weight of Surveillance on Tableau Public](https://public.tableau.com/app/profile/dina.g2725/viz/TheWeightofSurveillance/TheWeightofSurveillance)**

The story follows a cookie banner from top to bottom: what a "yes" means for your data, how the data was
collected, then eight steps (before you click, Accept all, the first seconds, Reject all, whether you can say no
for free, who gets your data, hidden data use, and a page to check any site from the sample), the answers, and
four habits for users.

## Results

Medians per site; Accept and Reject over the 449 sites with a consent banner. All numbers, their sources and the
script that reproduces them: [docs/results_numbers.md](docs/results_numbers.md).

| Group | Sites with banner | Tracking requests: no choice | Reject | Accept | Tracking companies after Accept |
|---|---|---|---|---|---|
| Media | 165 | 0 | 4 | 1,069* | 100* |
| Shopping | 118 | 0 | 3 | 81 | 11.5 |
| Services & entertainment | 96 | 0 | 2 | 91* | 9 |
| Finance & health | 48 | 0 | 0 | 28 | 4 |
| Public sector & education | 10 | 0 | 0 | 0.5 | 0 |
| Gambling | 12 | 0 | 2 | 37 | 5 |

\* Lower bound: on 60 media and 11 services sites the request flood after Accept filled the browser's memory.
Bracketing these sites, the true media median lies between 1,069 and 1,347 requests (100–114 companies); the
services median is not affected. Paired Wilcoxon tests (Holm-corrected) show the Accept effect in every group except
public sector, which has too few sites with a banner; details in [notebooks/statistics.ipynb](notebooks/statistics.ipynb).

- **Before a choice, tracking is smaller but not absent.** While the banner stays unanswered, the median site
  sends no further tracking requests. But during page load, before anyone could click, 195 of 446 sites with a
  banner already contact advertising companies.
- **"Accept all" opens the floodgates, above all on news sites:** about a thousand tracking requests to about a
  hundred companies in 30 seconds. Tracking starts within a fraction of a second of the click.
- **Reject mostly works, but not completely.** Median tracking after Reject is close to zero, yet any tracking in
  the 30-second window is more common after Reject (57% of sites) than when the user does nothing (32%): after a
  reject many pages load ads declared non-personalised, so ad-tech companies still receive requests.
- **Behind "Accept all": a whole ad-tech market.** Google receives tracking requests on 89% of the sites with a
  banner after Accept, Microsoft on 74%, and even the 15th most frequent company on more than half. After Reject,
  Google is still seen on 24% of the sites.
- **Paying instead of consenting:** 148 banners offer a paid, tracking-free subscription, 113 of them on media
  sites. On 82 of them (65 media sites, 39%) the crawler found no free way to reject. On the other 66 the crawler
  did close the banner with a reject, but a person cannot: on all 10 of these sites checked by hand (all media),
  the settings mark personalised advertising as required for free use. So 39% of media sites is a lower bound for
  banners without a free "no"; if the other 38 media sites of this kind are the same, it is 68% (113 of 165).

## Pipeline

```
CrUX top list ──► sample + categories (Python) ──► crawler (Node.js + Playwright)
                                                       │
                                                       ▼
                                           raw JSONL + screenshots (local)
                                                       │
                                        loader (Python) ▼
                                       DuckDB (local)  /  PostgreSQL (Neon)
                                                       │
                                                  dbt  ▼
                                    staging ─► classification ─► marts + tests
                                                       │
                                                       ▼
                                   analysis (Python) + Tableau story (Tableau Public)
```
Loading and the dbt build are orchestrated with Dagster (see [Orchestration](#orchestration-dagster)).

Each site is opened in a fresh Chrome, the banner is answered (or left alone), and every request in the next
30 seconds is recorded and matched against public tracker lists. Details: [docs/methodology.md](docs/methodology.md).

## Quick start

Requirements: Node.js 18+, Python 3.10+.

```bash
npm install
npx playwright install chromium
pip install -r requirements.txt
bash scripts/update_lists.sh                                         # download third-party tracker lists
node crawler/crawl.mjs --mock --out data/raw/mock --window 10        # offline self-test (~2 min)
python load/load_raw.py data/raw/<run>                               # JSONL -> DuckDB and PostgreSQL
python scripts/dbt.py build                                          # staging -> marts + tests
```

All commands, crawler options and output files: [docs/reproduce.md](docs/reproduce.md).

## Orchestration (Dagster)

Loading and transformation run as one Dagster pipeline (`orchestration/`):

```
data/raw/<crawl>/*.jsonl ─► raw/real_visits, raw/real_requests, raw/tcf_visits   (load/load_raw.py)
                                     │
                                     ▼
                  dbt seeds ─► staging ─► prep ─► marts                          (dagster-dbt: dbt build)
```

![Dagster job daily_pipeline: schedule, latest run and asset groups](docs/figures/dagster_job.png)

![Upstream lineage of fct_visits: raw tables, staging, prep](docs/figures/dagster_asset_detail.png)

![A run of daily_pipeline: loader steps, then dbt build with 35 checks passed](docs/figures/dagster_run.png)

- Every dbt model and seed is a Dagster asset, plus the three raw tables written by the existing loader (29 assets).
  The raw asset keys match the dbt sources, so one graph runs from the crawl files to the Tableau marts.
- dbt tests run as asset checks inside `dbt build`: a failing test turns the run red, and the models downstream
  of it are not rebuilt, so the marts keep their last tested version.
- Job `daily_pipeline` with schedule `daily_pipeline_schedule` (09:00, Europe/Berlin). A schedule fires only while
  Dagster is running; locally that is `dagster dev`.
- Steps run one after another in one process (`in_process_executor`): DuckDB allows one writing process at a time.
- Staging models declare their optional raw sources with `-- depends_on:`, so they appear in the dbt manifest and in
  the Dagster graph.
- Scope: DuckDB only. The Neon copy is still loaded with `load_raw.py --target postgres` and
  `scripts/dbt.py build --target neon`; the crawler runs separately (visible Chrome on several machines).

```bash
pip install -r requirements.txt
bash scripts/dagster_dev.sh      # UI at http://localhost:3000, run history in .dagster/
```

The crawl folders default to `data/raw/real_final` and `data/raw/tcf_merged`; another folder can be set in the
run config (Launchpad).

## Limitations

- Pages whose request flood after "Accept all" filled the browser's memory are stopped; their numbers are lower
  bounds.
- Reject results cover only sites where a reject could be clicked and verified (301 of 449 banner sites). On
  sites with a paid option, the crawler's reject may not be one a person can make (see
  [docs/results_numbers.md](docs/results_numbers.md#reject-options)).
- Server-side data sharing is not visible from the browser, so observed companies are a lower bound of who
  receives data.
- Requests before consent or after a reject are indicators, not proof of a legal violation.

Full list: [docs/methodology.md](docs/methodology.md#12-limitations).

## Documentation

| Document | Content |
|---|---|
| [docs/methodology.md](docs/methodology.md) | sample, crawl protocol, classification, metrics, statistics, limitations |
| [docs/results_numbers.md](docs/results_numbers.md) | headline numbers with their sources |
| [docs/reproduce.md](docs/reproduce.md) | commands to crawl, load, build and analyse |
| [docs/data_dictionary.md](docs/data_dictionary.md) | the marts used by Tableau and the notebook |
| [docs/business_questions.md](docs/business_questions.md) | the questions the project answers |
| [docs/recommendations.md](docs/recommendations.md) | recommendations by stakeholder group |
| [docs/duckdb_vs_postgres.md](docs/duckdb_vs_postgres.md) | comparison of the two databases |

## Data sources and licences

- Site sample: [Chrome UX Report top lists](https://github.com/zakird/crux-top-lists)
- [DuckDuckGo Tracker Blocklists](https://github.com/duckduckgo/tracker-blocklists) and [autoconsent](https://github.com/duckduckgo/autoconsent)
- [EasyList / EasyPrivacy / EasyList Germany](https://easylist.to/)

Copies of these lists are in `lists/` so that the classification can be reproduced. They keep their own licences:
EasyList, EasyPrivacy and EasyList Germany are dual-licensed (GPLv3 or CC BY-SA 3.0), the DuckDuckGo tracker
blocklist is CC BY-NC-SA 4.0 (non-commercial).
