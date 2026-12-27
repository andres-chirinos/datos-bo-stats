-- Evolución mensual de nuevas estrellas/forks y descargas en canales externos (PyPI y Zenodo)
-- Ejecutar desde la raíz del repo: duckdb < src/datos_bo_stats/queries/crecimiento_mensual_y_canales.sql

SELECT
  SUBSTR(event_date, 1, 7) AS year_month,
  SUM(CAST(new_stars AS INTEGER)) AS new_stars,
  SUM(CAST(new_forks AS INTEGER)) AS new_forks,
  COUNT(DISTINCT repo_id) AS active_repos
FROM read_csv('knowledge/datasets/engagement_events_daily.csv', all_varchar=true)
GROUP BY 1
ORDER BY 1;

SELECT
  channel,
  asset_id,
  MAX(version_or_doi) AS version_or_doi,
  MIN(metric_date) AS first_date,
  MAX(metric_date) AS last_date,
  SUM(TRY_CAST(downloads_without_mirrors AS BIGINT)) AS downloads_net_sum,
  SUM(TRY_CAST(downloads_with_mirrors AS BIGINT)) AS downloads_with_mirrors_sum,
  MAX(TRY_CAST(views_unique AS BIGINT)) AS zenodo_unique_views,
  MAX(TRY_CAST(downloads_unique AS BIGINT)) AS zenodo_unique_downloads
FROM read_csv('knowledge/datasets/external_distributions_daily.csv', all_varchar=true)
GROUP BY channel, asset_id
ORDER BY channel, asset_id;
