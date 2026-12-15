{{ config(tags=["sportmonks"]) }}

select sm_club_id, sm_club_name, espn_team_id, espn_team_name, league_key, name_score, squad_overlap
from {{ source('crosswalk', 'sportmonks_clubs') }}
