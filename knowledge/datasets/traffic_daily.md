---
type: Dataset
title: Tráfico Diario de Repositorios
description: Serie longitudinal acumulativa de vistas y clones diarios de GitHub Traffic API con trazabilidad explícita del
  estado de acceso.
resource: /datasets/traffic_daily.csv
tags:
- dataset
- traffic
- clones
- views
- TLP:CLEAR
sources:
- id: dp-datasets
  resource: /datasets/datapackage.yaml
  title: Data Package de series y cortes estadísticos de datos-bo
- id: regla-traffic
  resource: /rules/retencion_traffic_14d.md
  title: Retención de 14 Días y Acumulación Histórica de GitHub Traffic API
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
  - path: /datasets/traffic_daily.schema.json
    sha256: 3a97d284e28e092c1ecdb6c5b8e6fd2231eff1761ce895f77460df3f7a0461f6
    standard: tableschema/2.0
  distributions:
  - path: /datasets/traffic_daily.csv
    sha256: c928577dd36585530f95072e8920d701bb15ce82aa798d0e150dcbdb283938f6
    media_type: text/csv
  relations:
  - predicate: dct:spatial
    ref: https://www.wikidata.org/wiki/Q750
  - predicate: skos:relatedMatch
    ref: https://andreschirinos.com/datos-bo/
---

# Tráfico Diario de Repositorios

Tabla *append-only* a grano `(traffic_date, repo_id)` que acumula diariamente vistas de página (`views_total`, `views_unique`) y clones `git` (`clones_total`, `clones_unique`) provenientes de GitHub Traffic API.[^dp-datasets]

Supera el límite nativo de 14 días de retención de GitHub mediante capturas diarias automatizadas en GitHub Actions y reglas estrictas de no-sobrescritura detalladas en [Retención de 14 Días y Acumulación Histórica de GitHub Traffic API](../rules/retencion_traffic_14d.md).[^regla-traffic] Para interpretar los clones únicos diarios como señal de consumo real de datos, consultar [Clonadores Únicos Diarios](../variables/clones_unique.md).

[^dp-datasets]: Frictionless Data Package 2.0 y Table Schema 2.0 de `traffic_daily.csv`.
[^regla-traffic]: Regla operativa de retención de 14 días, alcance `GH_TRAFFIC_TOKEN` y degradación transparente.
