"""Every dbt model and seed as a Dagster asset; dbt tests become asset checks."""
from typing import Any, Mapping, Optional

import dagster as dg
from dagster_dbt import DagsterDbtTranslator, DbtCliResource, dbt_assets

from .project import wos_dbt


class WosTranslator(DagsterDbtTranslator):
    """Groups assets in the UI by dbt folder: seeds, staging, prep, marts."""

    def get_group_name(self, dbt_resource_props: Mapping[str, Any]) -> Optional[str]:
        if dbt_resource_props["resource_type"] == "seed":
            return "seeds"
        return dbt_resource_props["fqn"][1]  # fqn = ["wos", "staging", "stg_visits"]


@dbt_assets(manifest=wos_dbt.manifest_path, dagster_dbt_translator=WosTranslator())
def wos_dbt_assets(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    # `dbt build` = seed + run + test in graph order; a failing test stops everything downstream.
    yield from dbt.cli(["build"], context=context).stream()