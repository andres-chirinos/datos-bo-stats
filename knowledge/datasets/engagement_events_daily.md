---
type: Dataset
title: Eventos Diarios de Interacción Histórica
description: Serie diaria histórica de nuevas estrellas y forks humanos acumulados por repositorio desde su creación.
resource: /datasets/engagement_events_daily.csv
tags:
- dataset
- time-series
- stars
- forks
- TLP:CLEAR
sources:
- id: dp-datasets
  resource: /datasets/datapackage.yaml
  title: Data Package de series y cortes estadísticos de datos-bo
- id: github-activity-api
  resource: https://docs.github.com/en/rest/activity/starring
  title: GitHub REST API — Stargazers con timestamps y Forks
generated:
  by: antigravity/gemini-2.5-pro
  at: '2026-12-27T03:18:00Z'
status: draft
x-odkn:
  coverage:
    temporal:
      start: '2024-10-21'
      end: '2026-12-07'
      accrual_periodicity: P1D
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 7f8b470ac83af643ae81d342b2eb1090dd392741c7112eca65de920e8bd48d01
    standard: datapackage/2.0
  contracts:
  - path: /datasets/engagement_events_daily.schema.json
    sha256: 4c7e8d598e496d18ec3df89e78fb0afa8c161359b22b619442abe3c35872edf7
    standard: tableschema/2.0
  distributions:
  - path: /datasets/engagement_events_daily.csv
    sha256: 512d57c1c728cdb24540e9321d12c85e8d34e52ff9c1606ad1b6adb3447ac11e
    media_type: text/csv
  relations:
  - predicate: dct:spatial
    ref: https://www.wikidata.org/wiki/Q750
  - predicate: skos:relatedMatch
    ref: https://andreschirinos.com/datos-bo/
---

# Eventos Diarios de Interacción Histórica

Serie cronológica diaria a grano `(event_date, repo_id)` reconstruida retrospectivamente a partir de las marcas de tiempo de `forks` y `stargazers` (`application/vnd.github.star+json`) filtrando cuentas automatizadas.[^github-activity-api]

Permite medir velocidad de crecimiento mensual, picos de difusión tras lanzamientos o publicaciones académicas y curvas acumuladas por repositorio canónico ([Identificador Canónico de Repositorio](../variables/repo_id.md)).[^dp-datasets]

Nota de cobertura: en ejecuciones donde el token carece de permiso sobre el endpoint `/stargazers`, la serie refleja únicamente eventos diarios de `forks` hasta que el flujo de GitHub Actions se ejecute con `GITHUB_TOKEN` o `GH_TRAFFIC_TOKEN` con alcance estándar.

[^dp-datasets]: Frictionless Data Package 2.0 y Table Schema 2.0 de `engagement_events_daily.csv`.
[^github-activity-api]: Endpoints históricos de GitHub REST API para forks y stargazers fechados.
