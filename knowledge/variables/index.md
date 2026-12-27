# Variables Clave

* [Identificador Canónico de Repositorio](repo_id.md) - Variable clave Contract-First enlazada a la clasificación oficial de repositorios canónicos del ecosistema datos-bo.
* [Rol en el Ecosistema datos-bo](ecosystem_role.md) - Variable categórica controlada que clasifica cada repositorio según su rol estructural en DataMesh Bolivia.
* [Actores Externos Únicos](unique_external_actors.md) - Indicador de alcance humano comunitario deduplicado por repositorio excluyendo cuentas bot y el mantenedor principal.
* [Clonadores Únicos Diarios](clones_unique.md) - Indicador de consumo técnico diario proveniente de GitHub Traffic API con advertencias de ventana de 14 días y agregación temporal.

## Schema Index

| Resource | Column | Type | Local Variable | Relation |
| :--- | :--- | :--- | :--- | :--- |
| `classification` | `code` | `string` | — | — |
| `classification` | `label` | `string` | — | — |
| `classification` | `notes` | `string` | — | — |
| `classification` | `parent_code` | `string` | — | — |
| `classification` | `valid_from` | `date` | — | — |
| `classification` | `valid_to` | `date` | — | — |
| `ecosystem_reach_snapshots` | `bots_excluded_count` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `forks_sum` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `multi_repo_external_actors_2plus` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `multi_repo_external_actors_3plus` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `release_downloads_sum` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `repos_available` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `repos_tracked` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `scope_code` | `string` | — | — |
| `ecosystem_reach_snapshots` | `scope_type` | `string` | — | — |
| `ecosystem_reach_snapshots` | `snapshot_date` | `date` | — | — |
| `ecosystem_reach_snapshots` | `stargazers_coverage_complete` | `boolean` | — | — |
| `ecosystem_reach_snapshots` | `stars_sum` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `unique_actors_all_dedup` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `unique_contributors_dedup` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `unique_external_actors_dedup` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `unique_forkers_dedup` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `unique_issue_pr_authors_dedup` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `unique_stargazers_dedup` | `integer` | — | — |
| `ecosystem_reach_snapshots` | `watchers_sum` | `integer` | — | — |
| `ecosystem_roles` | `code` | `string` | — | — |
| `ecosystem_roles` | `label` | `string` | — | — |
| `ecosystem_roles` | `notes` | `string` | — | — |
| `ecosystem_roles` | `parent_code` | `string` | — | — |
| `ecosystem_roles` | `valid_from` | `date` | — | — |
| `ecosystem_roles` | `valid_to` | `date` | — | — |
| `engagement_events_daily` | `cumulative_forks` | `integer` | — | — |
| `engagement_events_daily` | `cumulative_stars` | `integer` | — | — |
| `engagement_events_daily` | `ecosystem_role` | `string` | — | — |
| `engagement_events_daily` | `event_date` | `date` | — | — |
| `engagement_events_daily` | `new_forks` | `integer` | — | — |
| `engagement_events_daily` | `new_stars` | `integer` | — | — |
| `engagement_events_daily` | `repo_id` | `string` | — | — |
| `external_distributions_daily` | `asset_id` | `string` | — | — |
| `external_distributions_daily` | `channel` | `string` | — | — |
| `external_distributions_daily` | `downloads_unique` | `integer` | — | — |
| `external_distributions_daily` | `downloads_with_mirrors` | `integer` | — | — |
| `external_distributions_daily` | `downloads_without_mirrors` | `integer` | — | — |
| `external_distributions_daily` | `metric_date` | `date` | — | — |
| `external_distributions_daily` | `status` | `string` | — | — |
| `external_distributions_daily` | `version_or_doi` | `string` | — | — |
| `external_distributions_daily` | `views_total` | `integer` | — | — |
| `external_distributions_daily` | `views_unique` | `integer` | — | — |
| `repo_identificadores` | `cardinality` | `string` | — | — |
| `repo_identificadores` | `rule_ref` | `string` | — | — |
| `repo_identificadores` | `source_code` | `string` | — | — |
| `repo_identificadores` | `target_code` | `string` | — | — |
| `repo_identificadores` | `valid_from` | `date` | — | — |
| `repo_identificadores` | `valid_to` | `date` | — | — |
| `repo_identificadores` | `weight` | `number` | — | — |
| `repo_metrics_snapshots` | `archived` | `boolean` | — | — |
| `repo_metrics_snapshots` | `bundle_ids` | `string` | — | — |
| `repo_metrics_snapshots` | `created_date` | `date` | — | — |
| `repo_metrics_snapshots` | `declared_repo_id` | `string` | — | — |
| `repo_metrics_snapshots` | `ecosystem_role` | `string` | [ecosystem_role.md](ecosystem_role.md) | `dct:conformsTo` -> `/classifications/ecosystem_roles.md`; `skos:exactMatch` -> `/classifications/ecosystem_roles.md` |
| `repo_metrics_snapshots` | `extraction_status` | `string` | — | — |
| `repo_metrics_snapshots` | `federation_status` | `string` | — | — |
| `repo_metrics_snapshots` | `forks_total` | `integer` | — | — |
| `repo_metrics_snapshots` | `has_pages` | `boolean` | — | — |
| `repo_metrics_snapshots` | `language` | `string` | — | — |
| `repo_metrics_snapshots` | `license_spdx` | `string` | — | — |
| `repo_metrics_snapshots` | `open_issues_total` | `integer` | — | — |
| `repo_metrics_snapshots` | `owner` | `string` | — | — |
| `repo_metrics_snapshots` | `pushed_date` | `date` | — | — |
| `repo_metrics_snapshots` | `release_downloads_total` | `integer` | — | — |
| `repo_metrics_snapshots` | `releases_count` | `integer` | — | — |
| `repo_metrics_snapshots` | `repo_id` | `string` | [repo_id.md](repo_id.md) | `dct:conformsTo` -> `/classifications/repositorios_datos_bo.md`; `skos:exactMatch` -> `/classifications/repositorios_datos_bo.md` |
| `repo_metrics_snapshots` | `snapshot_date` | `date` | — | — |
| `repo_metrics_snapshots` | `stargazers_access_status` | `string` | — | — |
| `repo_metrics_snapshots` | `stars_total` | `integer` | — | — |
| `repo_metrics_snapshots` | `traffic_access_status` | `string` | — | — |
| `repo_metrics_snapshots` | `traffic_clones_14d_total` | `integer` | — | — |
| `repo_metrics_snapshots` | `traffic_clones_14d_unique` | `integer` | — | — |
| `repo_metrics_snapshots` | `traffic_views_14d_total` | `integer` | — | — |
| `repo_metrics_snapshots` | `traffic_views_14d_unique` | `integer` | — | — |
| `repo_metrics_snapshots` | `unique_actors_all` | `integer` | — | — |
| `repo_metrics_snapshots` | `unique_contributors` | `integer` | — | — |
| `repo_metrics_snapshots` | `unique_external_actors` | `integer` | [unique_external_actors.md](unique_external_actors.md) | — |
| `repo_metrics_snapshots` | `unique_forkers` | `integer` | — | — |
| `repo_metrics_snapshots` | `unique_issue_pr_authors` | `integer` | — | — |
| `repo_metrics_snapshots` | `unique_stargazers` | `integer` | — | — |
| `repo_metrics_snapshots` | `watchers_total` | `integer` | — | — |
| `repositorios_datos_bo` | `code` | `string` | — | — |
| `repositorios_datos_bo` | `label` | `string` | — | — |
| `repositorios_datos_bo` | `notes` | `string` | — | — |
| `repositorios_datos_bo` | `parent_code` | `string` | — | — |
| `repositorios_datos_bo` | `valid_from` | `date` | — | — |
| `repositorios_datos_bo` | `valid_to` | `date` | — | — |
| `traffic_daily` | `access_status` | `string` | — | — |
| `traffic_daily` | `captured_at` | `datetime (date-time)` | — | — |
| `traffic_daily` | `clones_total` | `integer` | — | — |
| `traffic_daily` | `clones_unique` | `integer` | [clones_unique.md](clones_unique.md) | — |
| `traffic_daily` | `ecosystem_role` | `string` | — | — |
| `traffic_daily` | `repo_id` | `string` | — | — |
| `traffic_daily` | `traffic_date` | `date` | — | — |
| `traffic_daily` | `views_total` | `integer` | — | — |
| `traffic_daily` | `views_unique` | `integer` | — | — |
