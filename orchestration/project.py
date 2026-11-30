"""Paths and the dbt project shared by all Dagster assets."""
import os
from pathlib import Path

from dagster_dbt import DbtProject

ROOT = Path(__file__).resolve().parent.parent
WAREHOUSE = ROOT / "data" / "warehouse"
DUCKDB_PATH = WAREHOUSE / "wos.duckdb"

# Same settings as scripts/dbt.py: dbt reads the DuckDB path from this variable (see dbt/profiles.yml).
os.environ.setdefault("DBT_DUCKDB_PATH", str(DUCKDB_PATH))
WAREHOUSE.mkdir(parents=True, exist_ok=True)

wos_dbt = DbtProject(
    project_dir=ROOT / "dbt",
    profiles_dir=ROOT / "dbt",
    target="duckdb",
)
# Under `dagster dev`, run `dbt parse` on start so dbt/target/manifest.json is always up to date.
wos_dbt.prepare_if_dev()

# Fresh clone outside `dagster dev` (e.g. `dagster job execute`): create the manifest once.
if not wos_dbt.manifest_path.exists():
    wos_dbt.preparer.prepare(wos_dbt)