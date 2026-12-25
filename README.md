# Brann Football Analytics

A data pipeline for collecting Eliteserien match results, goal contributions, and lineups, storing them in DuckDB, and transforming them with dbt for football analysis.

## Architecture

```
src/
├── utils.py           # Web scraping functions
├── config.py          # Configuration and paths
└── ingest_data.py     # Data ingestion pipeline → DuckDB

dbt/                   # Data transformation layer
├── models/
│   ├── staging/       # Raw data cleaning
│   └── marts/         # Analytics-ready tables
└── profiles.yml       # DuckDB connection

data/
└── brann.duckdb       # DuckDB database
```

## Quick Start

### 1. Install Dependencies
```bash
uv sync
```

### 2. Create the Data Directory and Database
Run these commands from the repository root. Create both the directory and the DuckDB file before starting ingestion:
```bash
uv run python -c "from pathlib import Path; Path('data').mkdir(exist_ok=True)"
uv run python -c "import duckdb; duckdb.connect('data/brann.duckdb').close()"
```

### 3. Run Data Ingestion
Run the ingestion script yourself from the repository root:
```bash
uv run python src/ingest_data.py
```

The script fetches and loads match results and goal-scorer rows for the configured current Eliteserien season. It requires the `data/brann.duckdb` file created in the previous step. Other datasets, including FotMob goal contributions and lineups, are ingested from their corresponding cells in `ingest_data.ipynb`.

The FotMob results cell in `ingest_data.ipynb` reads the public fixtures page at `https://www.fotmob.com/leagues/59/fixtures/eliteserien?season=2026&group=by-round`; replace `2026` to select another season. It stores finished matches only. If the notebook was already running when the scraper changed, restart the kernel before rerunning the import and ingestion cells.

The FotMob match-report cell uses the fixture match IDs to fetch Norwegian ticker commentary from `data.fotmob.com`. Matches without a Norwegian ticker are reported in the notebook output and do not prevent other matches in the season from being saved. The saved rows include `event_type`/`event_category`, `event_title` (`key`/`value`), event timing, and player columns for scorer/assist/card plus primary and secondary players when FotMob provides player references.

For Transfermarkt squad history (all Eliteserien clubs, seasons 2021-2026), run:
```bash
uv run python -m src.ingest_squads
```
This writes:
- `data/eliteserien_squads_2021_2026.parquet`
- `data/eliteserien_squads_2021_2026.csv`
- DuckDB table `raw_eliteserien_squads_2021_2026` in `data/brann.duckdb`

The squad dataset includes `season`, `team_name`, `player_name`, `date_of_birth`, `contract_until`, and market value (`market_value_text`, `market_value_eur`).

### 4. Run dbt Transformations
```bash
cd dbt
uv run dbt run
```

This builds the available analytics tables:
- `dim_teams` - Canonical team names by season
- `fct_goal_contributions` - FotMob goal events, including the `is_own_goal` flag
- `fct_league_standings` - Cumulative league table by matchday
- `fct_lineups` - FotMob player lineups and substitution details
- `fct_matches` - Match results, parsed scores, and winner

## Data Pipeline Flow

```
Web Sources (FotMob, Transfermarkt)
         ↓
   src/utils.py scraping
         ↓
 ingest_data.py and ingest_data.ipynb (DuckDB raw tables)
         ↓
   dbt models
         ↓
  dbt analytics marts
         ↓
  Agent queries analytics
```

## Notebooks

- `notebook.ipynb` - Exploration and analysis notebooks

## TODO

- Rerun the lineup ingestion function so `raw_eliterserien_lineups_*` is refreshed after the latest scraper changes.
- Scrape match statistics 
- Evaluate JEV-based domain routing for the SQL agent. Route questions to
  domain-specific schema context (for example, goals/assists, league standings,
  matches, or lineups) before SQL generation to reduce prompt tokens and
  schema-related SQL retries. Measure cost, latency, retry rate, and answer
  quality against the current full-guide approach before integrating it.