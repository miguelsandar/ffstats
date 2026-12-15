{{ config(tags=["sportmonks"]) }}

select sm_player_id, espn_player_id, sm_name, espn_name, name_score
from {{ source('crosswalk', 'sportmonks_players') }}
