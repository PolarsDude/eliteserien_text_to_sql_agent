"""Scrape and persist Eliteserien squad history for 2021-2026 seasons."""
from __future__ import annotations

from pathlib import Path

import duckdb
import polars as pl

from src.config import DB_PATH, DATA_DIR
from src.utils import scrape_eliteserien_squads_for_seasons


START_YEAR = 2021
END_YEAR = 2026
SEASONS = [(season_year - 1, season_year) for season_year in range(START_YEAR, END_YEAR + 1)]
PARQUET_PATH = DATA_DIR / f"eliteserien_squads_{START_YEAR}_{END_YEAR}.parquet"
CSV_PATH = DATA_DIR / f"eliteserien_squads_{START_YEAR}_{END_YEAR}.csv"
TABLE_NAME = f"raw_eliteserien_squads_{START_YEAR}_{END_YEAR}"


def build_squad_dataset() -> pl.DataFrame:
    """Fetch squads for all Eliteserien teams from 2021 through 2026."""
    rows = scrape_eliteserien_squads_for_seasons(
        seasons=SEASONS,
        delay_seconds=1.5,
        season_delay_seconds=2.0,
        timeout_seconds=30,
    )
    if not rows:
        raise RuntimeError("Ingen spillerdata ble hentet fra Transfermarkt.")

    dataset_rows = [
        {
            "season": row["season"],
            "team_name": row["team_name"],
            "player_name": row["player_name"],
            "date_of_birth": row["date_of_birth"],
            "contract_until": row["contract_until"],
            "market_value_text": row["market_value_text"],
            "market_value_eur": row["market_value_eur"],
            "snapshot_at": row["snapshot_at"],
            "team_id": row["team_id"],
            "player_id": row["player_id"],
        }
        for row in rows
    ]

    return pl.DataFrame(dataset_rows).sort(["season", "team_name", "player_name"])


def persist_squad_dataset(dataset: pl.DataFrame) -> None:
    """Store the dataset as Parquet/CSV and as a DuckDB table."""
    DATA_DIR.mkdir(exist_ok=True)
    dataset.write_parquet(PARQUET_PATH)
    dataset.write_csv(CSV_PATH)

    with duckdb.connect(str(DB_PATH)) as connection:
        connection.execute(
            f"CREATE OR REPLACE TABLE {TABLE_NAME} AS "
            "SELECT * FROM read_parquet(?)",
            [str(PARQUET_PATH)],
        )


def main() -> None:
    dataset = build_squad_dataset()
    persist_squad_dataset(dataset)
    print(
        f"Lagret {len(dataset)} rader i {PARQUET_PATH.name}, "
        f"{CSV_PATH.name} og tabellen {TABLE_NAME}.",
        flush=True,
    )


if __name__ == "__main__":
    main()
