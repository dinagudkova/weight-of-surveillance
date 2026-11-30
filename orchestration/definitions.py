"""Dagster entry point for the Weight of Surveillance pipeline.

Start the UI from the repository root:  bash scripts/dagster_dev.sh
"""
import dagster as dg
from dagster_dbt import DbtCliResource

from .dbt_assets import wos_dbt_assets
from .project import wos_dbt

defs = dg.Definitions(
    assets=[wos_dbt_assets],
    resources={"dbt": DbtCliResource(project_dir=wos_dbt)},
)