"""Dagster entry point for the Weight of Surveillance pipeline.

Start the UI from the repository root:  bash scripts/dagster_dev.sh
"""
import dagster as dg


@dg.asset(group_name="demo", description="Test asset: checks that Dagster finds this file.")
def hello() -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata={"message": "hello from Dagster"})


@dg.asset(group_name="demo", deps=[hello], description="Runs after hello: shows how deps set the order.")
def hello_downstream() -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata={"message": "hello ran first"})


defs = dg.Definitions(assets=[hello, hello_downstream])