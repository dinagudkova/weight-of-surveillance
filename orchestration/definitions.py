"""Dagster entry point for the Weight of Surveillance pipeline.

Start the UI from the repository root:  bash scripts/dagster_dev.sh
"""
import dagster as dg
from dagster_dbt import DbtCliResource

from .dbt_assets import wos_dbt_assets
from .project import wos_dbt
from .raw_assets import raw_real_crawl, raw_tcf_crawl

daily_pipeline = dg.define_asset_job(
    "daily_pipeline",
    selection=dg.AssetSelection.all(),
    description="Load crawl results into DuckDB, then build and test all dbt models.",
)

daily_schedule = dg.ScheduleDefinition(
    name="daily_pipeline_schedule",
    job=daily_pipeline,
    cron_schedule="0 9 * * *",  # every day at 09:00
    execution_timezone="Europe/Berlin",
)

defs = dg.Definitions(
    assets=[raw_real_crawl, raw_tcf_crawl, wos_dbt_assets],
    jobs=[daily_pipeline],
    schedules=[daily_schedule],
    resources={"dbt": DbtCliResource(project_dir=wos_dbt)},
    # DuckDB allows one writing process at a time: run steps one after another in a single process.
    executor=dg.in_process_executor,
)