"""El proyecto dbt compila: referencias, fuentes, seeds y YAML son coherentes.

No necesita datos: `dbt parse` no consulta la base de datos. Los tests de calidad
de los datos (unicidad, integridad referencial, SCD2…) se ejecutan con
`uv run ffstats gold` sobre los datos reales.
"""

from __future__ import annotations

from dbt.cli.main import dbtRunner

from ffstats.paths import TRANSFORM_DIR


def test_dbt_project_parses(tmp_path, monkeypatch):
    monkeypatch.setenv("FFSTATS_DATA_DIR", str(tmp_path))
    project = str(TRANSFORM_DIR)
    result = dbtRunner().invoke(
        [
            "parse",
            "--project-dir",
            project,
            "--profiles-dir",
            project,
            "--target-path",
            str(tmp_path / "target"),
            "--log-path",
            str(tmp_path / "logs"),
            "--no-partial-parse",
        ]
    )
    assert result.success, result.exception

    manifest = result.result
    models = {n.name for n in manifest.nodes.values() if n.resource_type == "model"}
    expected = {
        "agg_player_season",
        "dim_player",
        "dim_player_history",
        "dim_club",
        "dim_league",
        "dim_season",
        "fct_player_match",
        "fct_player_match_espn",
        "fct_player_season",
        "fct_player_season_metric",
        "fct_player_season_sportmonks",
        "fct_shot",
        "fct_team_match",
        "mart_player_season",
        "mart_player_season_stats",
        "metric_credibility",
    }
    assert expected <= models

    # La foto de Sportmonks solo existe en local: sus modelos llevan una etiqueta para
    # poder omitirlos (src/ffstats/gold.py) y nada más depende de ellos.
    nodes = [n for n in manifest.nodes.values() if n.resource_type == "model"]
    tagged = {n.name for n in nodes if "sportmonks" in n.tags}
    assert tagged == {n for n in models if "sportmonks" in n}
    dependants = {
        n.name
        for n in nodes
        if n.name not in tagged and any("sportmonks" in d for d in n.depends_on.nodes)
    }
    assert not dependants
