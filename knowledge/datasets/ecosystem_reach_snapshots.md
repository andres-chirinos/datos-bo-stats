---
type: Dataset
title: Alcance Deduplicado del Ecosistema
description: Serie diaria de usuarios humanos únicos deduplicados a través de todos los repositorios de datos-bo por ecosistema,
  rol y propietario.
resource: /datasets/ecosystem_reach_snapshots.csv
tags:
- dataset
- reach
- deduplication
- adoption
- TLP:CLEAR
sources:
- id: dp-datasets
  resource: /datasets/datapackage.yaml
  title: Data Package de series y cortes estadísticos de datos-bo
- id: regla-dedup
  resource: /rules/deduplicacion_actores_externos.md
  title: Deduplicación de Actores Externos y Exclusión de Bots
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
  - path: /datasets/ecosystem_reach_snapshots.schema.json
    sha256: 4e5a4551aaa76dcc7a9a280ff221695ede7aa4259284ca0f652319593f6dfd40
    standard: tableschema/2.0
  distributions:
  - path: /datasets/ecosystem_reach_snapshots.csv
    sha256: 144dacf5c79da1c59f6f871b9ee0198fbd1d75d2a4da78ede698209fa82baa4a
    media_type: text/csv
  lineage:
  - relation: prov:wasDerivedFrom
    path: /datasets/repo_metrics_snapshots.md
    title: Cortes de Métricas por Repositorio
  relations:
  - predicate: dct:spatial
    ref: https://www.wikidata.org/wiki/Q750
  - predicate: skos:relatedMatch
    ref: https://andreschirinos.com/datos-bo/
---

# Alcance Deduplicado del Ecosistema

Indicador principal para responder **cuántas personas distintas usan o interactúan con `datos-bo`**, deduplicando cuentas humanas a través de todos los repositorios del ecosistema y segmentando por alcance global (`ecosystem=all`), rol estructural (`ecosystem_role`) y propietario (`owner`).[^dp-datasets]

A diferencia de sumar `stars_total` o `forks_total` entre repositorios —lo cual sobreestima usuarios cuando una misma persona interactúa con múltiples datasets—, esta tabla ejecuta la unión de conjuntos en memoria siguiendo [Deduplicación de Actores Externos y Exclusión de Bots](../rules/deduplicacion_actores_externos.md) sin persistir nombres de usuario individuales (`has_personal_data: false`).[^regla-dedup]

También cuantifica la profundidad de adopción comunitaria mediante `multi_repo_external_actors_2plus` y `multi_repo_external_actors_3plus` (usuarios externos que interactúan con 2+ o 3+ repositorios). La columna `stargazers_coverage_complete` indica de manera explícita si el token de captura tuvo acceso completo al listado de stargazers; cuando es `false`, `unique_external_actors_dedup` constituye una cota inferior basada en forkers, contribuidores y autores de issues/PRs.

[^dp-datasets]: Frictionless Data Package 2.0 y Table Schema 2.0 de `ecosystem_reach_snapshots.csv`.
[^regla-dedup]: Regla de deduplicación de cuentas humanas, exclusión de bots y protección de privacidad.
