-- Resumen ejecutivo: cuánta gente única usa o interactúa con el ecosistema datos-bo
-- Ejecutar desde la raíz del repo: duckdb < src/datos_bo_stats/queries/resumen_uso_ecosistema.sql

WITH latest_reach AS (
  SELECT *
  FROM read_csv('knowledge/datasets/ecosystem_reach_snapshots.csv', all_varchar=true)
  WHERE snapshot_date = (
    SELECT MAX(snapshot_date)
    FROM read_csv('knowledge/datasets/ecosystem_reach_snapshots.csv', all_varchar=true)
  )
)
SELECT
  snapshot_date,
  scope_type,
  scope_code,
  CAST(repos_tracked AS INTEGER) AS repos_tracked,
  CAST(repos_available AS INTEGER) AS repos_available,
  CAST(stars_sum AS INTEGER) AS stars_sum,
  CAST(forks_sum AS INTEGER) AS forks_sum,
  CAST(release_downloads_sum AS INTEGER) AS release_downloads_sum,
  CAST(unique_actors_all_dedup AS INTEGER) AS unique_actors_all_dedup,
  CAST(unique_external_actors_dedup AS INTEGER) AS unique_external_actors_dedup,
  CAST(multi_repo_external_actors_2plus AS INTEGER) AS multi_repo_users_2plus,
  CAST(multi_repo_external_actors_3plus AS INTEGER) AS multi_repo_users_3plus
FROM latest_reach
ORDER BY
  CASE scope_type WHEN 'ecosystem' THEN 0 WHEN 'ecosystem_role' THEN 1 ELSE 2 END,
  unique_external_actors_dedup DESC;
