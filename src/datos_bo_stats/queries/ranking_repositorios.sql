-- Ranking de repositorios de datos-bo con resolución explícita de alias 1:1 y cuarentena 1:0
-- Ejecutar desde la raíz del repo: duckdb < src/datos_bo_stats/queries/ranking_repositorios.sql

WITH latest_snaps AS (
  SELECT *
  FROM read_csv('knowledge/datasets/repo_metrics_snapshots.csv', all_varchar=true)
  WHERE snapshot_date = (
    SELECT MAX(snapshot_date)
    FROM read_csv('knowledge/datasets/repo_metrics_snapshots.csv', all_varchar=true)
  )
),
cw AS (
  SELECT *
  FROM read_csv('knowledge/crosswalks/repo_identificadores.csv', all_varchar=true)
)
SELECT
  s.declared_repo_id,
  COALESCE(NULLIF(cw.target_code, ''), '[UNMAPPED 1:0]') AS canonical_repo_id,
  cw.cardinality,
  s.ecosystem_role,
  s.federation_status,
  s.extraction_status,
  TRY_CAST(s.stars_total AS INTEGER) AS stars_total,
  TRY_CAST(s.forks_total AS INTEGER) AS forks_total,
  TRY_CAST(s.release_downloads_total AS INTEGER) AS release_downloads_total,
  TRY_CAST(s.unique_external_actors AS INTEGER) AS unique_external_actors,
  TRY_CAST(s.traffic_views_14d_unique AS INTEGER) AS views_14d_unique,
  TRY_CAST(s.traffic_clones_14d_unique AS INTEGER) AS clones_14d_unique
FROM latest_snaps s
LEFT JOIN cw ON s.declared_repo_id = cw.source_code
ORDER BY unique_external_actors DESC NULLS LAST, stars_total DESC NULLS LAST, s.declared_repo_id;
