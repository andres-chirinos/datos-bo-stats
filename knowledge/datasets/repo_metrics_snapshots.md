---
type: Dataset
title: Cortes de Métricas por Repositorio
description: Cortes diarios por repositorio de métricas públicas de GitHub, actores externos únicos, descargas de releases
  y tráfico en ventana de 14 días.
resource: /datasets/repo_metrics_snapshots.csv
tags:
- dataset
- github
- adoption
- datos-bo
- TLP:CLEAR
sources:
- id: dp-datasets
  resource: /datasets/datapackage.yaml
  title: Data Package de series y cortes estadísticos de datos-bo
- id: github-rest-api
  resource: https://docs.github.com/en/rest/repos/repos
  title: GitHub REST API — Repositories, Activity, Releases y Traffic
- id: regla-alias-404
  resource: /rules/resolucion_alias_y_404.md
  title: Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios
generated:
  by: antigravity/gemini-2.5-pro
  at: '2026-12-27T03:18:00Z'
status: draft
x-odkn:
  coverage:
    temporal:
      start: '2026-12-27'
      end: '2026-12-30'
      accrual_periodicity: P1D
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 7f8b470ac83af643ae81d342b2eb1090dd392741c7112eca65de920e8bd48d01
    standard: datapackage/2.0
  contracts:
  - path: /datasets/repo_metrics_snapshots.schema.json
    sha256: e186fa9f2963ec83d9eb28a99b5c19d799484e5594994a3beb7ca6ff31bea899
    standard: tableschema/2.0
  distributions:
  - path: /datasets/repo_metrics_snapshots.csv
    sha256: b6aa983d3bfe1a5a9a1a0faea436a7d6e459b9811b2c1ac444ca4127039f6b6b
    media_type: text/csv
  relations:
  - predicate: dct:spatial
    ref: https://www.wikidata.org/wiki/Q750
  - predicate: skos:relatedMatch
    ref: https://andreschirinos.com/datos-bo/
---

# Cortes de Métricas por Repositorio

Fotografía diaria (*append-only*) a grano `(snapshot_date, declared_repo_id)` de todos los repositorios vinculados a `datos-bo`, consolidando métricas de visibilidad (`stars_total`, `watchers_total`), reutilización técnica (`forks_total`, `release_downloads_total`), alcance humano externo (`unique_external_actors`) y tráfico de 14 días.[^github-rest-api]

La definición física de columnas y restricciones vive exclusivamente en `repo_metrics_snapshots.schema.json` y `datapackage.yaml`.[^dp-datasets] Para el significado semántico de las columnas clave, consultar [Identificador Canónico de Repositorio](../variables/repo_id.md), [Rol en el Ecosistema datos-bo](../variables/ecosystem_role.md) y [Actores Externos Únicos](../variables/unique_external_actors.md).

Todos los repositorios descubiertos se preservan sin descartes silenciosos: los renombrados (`extraction_status = "redirected"`) y los inaccesibles (`extraction_status = "not_found"`) se trazan mediante [Crosswalk de Identificadores de Repositorios](../crosswalks/repo_identificadores.md) y [Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios](../rules/resolucion_alias_y_404.md).[^regla-alias-404] Cuando el token activo carece de permiso sobre `/stargazers` o `/traffic/*`, las columnas afectadas permanecen nulas con su estado explícito en `stargazers_access_status` y `traffic_access_status`.

[^dp-datasets]: Frictionless Data Package 2.0 y Table Schema 2.0 de `repo_metrics_snapshots.csv`.
[^github-rest-api]: Endpoints oficiales de GitHub REST API consultados de forma secuencial.
[^regla-alias-404]: Regla de mapeo `1:1` de redirecciones y cuarentena `1:0` de referencias 404.
