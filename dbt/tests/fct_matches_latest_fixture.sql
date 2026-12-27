with raw_matches as (
    {{ union_tables_by_prefix('raw_eliteserien_results_') }}
),

latest_raw as (
    select
        season,
        matchday,
        home_team,
        away_team,
        count(*) as fixture_count,
        max(date) as latest_date
    from raw_matches
    group by season, matchday, home_team, away_team
),

model_matches as (
    select
        season,
        matchday,
        home_team,
        away_team,
        count(*) as match_count,
        max(date) as latest_date
    from {{ ref('fct_matches') }}
    group by season, matchday, home_team, away_team
)

select
    coalesce(raw.season, model.season) as season,
    coalesce(raw.matchday, model.matchday) as matchday,
    coalesce(raw.home_team, model.home_team) as home_team,
    coalesce(raw.away_team, model.away_team) as away_team,
    raw.latest_date as raw_latest_date,
    model.latest_date as model_latest_date,
    model.match_count
from latest_raw as raw
full outer join model_matches as model
    on raw.season is not distinct from model.season
    and raw.matchday is not distinct from model.matchday
    and raw.home_team is not distinct from model.home_team
    and raw.away_team is not distinct from model.away_team
where model.match_count is distinct from 1
    or raw.fixture_count is null
    or raw.latest_date is distinct from model.latest_date
