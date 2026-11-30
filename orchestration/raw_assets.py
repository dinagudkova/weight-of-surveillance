"""Crawl results (JSONL) loaded into DuckDB raw tables with the existing loader (load/load_raw.py).

The asset keys match the dbt sources (raw/real_visits, ...), so Dagster connects them to the dbt models.
"""
import duckdb
import dagster as dg

from load.load_raw import load_duckdb

from .project import DUCKDB_PATH, ROOT


class RealCrawlConfig(dg.Config):
    """Folder with visits.jsonl and requests.jsonl, relative to the repository root."""
    folder: str = "data/raw/real_final"


class TcfCrawlConfig(dg.Config):
    folder: str = "data/raw/tcf_merged"


def load_crawl(context: dg.AssetExecutionContext, folder: str, dataset: str, tables: list[str]):
    path = (ROOT / folder).resolve()
    missing = [f for f in ("visits.jsonl", "requests.jsonl") if not (path / f).exists()]
    if missing:
        raise dg.Failure(f"{path} has no {', '.join(missing)}: check the folder in the run config.")

    context.log.info(f"Loading {path} as dataset '{dataset}' into {DUCKDB_PATH}")
    load_duckdb(path, DUCKDB_PATH, dataset)  # full reload; also appends to data/warehouse/load_log.csv

    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        for table in tables:
            rows = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
            yield dg.MaterializeResult(
                asset_key=["raw", table],
                metadata={"rows": rows, "source_folder": folder},
            )


@dg.multi_asset(
    specs=[
        dg.AssetSpec(["raw", "real_visits"], group_name="raw", description="Real-browser crawl: one row per visit."),
        dg.AssetSpec(["raw", "real_requests"], group_name="raw", description="Real-browser crawl: one row per request."),
    ],
)
def raw_real_crawl(context: dg.AssetExecutionContext, config: RealCrawlConfig):
    yield from load_crawl(context, config.folder, "real", ["real_visits", "real_requests"])


@dg.multi_asset(
    specs=[dg.AssetSpec(["raw", "tcf_visits"], group_name="raw",
                        description="Consent-vendor crawl (promise vs reality): visits only.")],
)
def raw_tcf_crawl(context: dg.AssetExecutionContext, config: TcfCrawlConfig):
    yield from load_crawl(context, config.folder, "tcf", ["tcf_visits"])