---
type: Dataset
title: Distribución Externa en PyPI y Zenodo
description: Serie diaria de descargas de paquetes Python (datos-bo y odkn) en PyPI y vistas/descargas del DOI de DataMesh
  Bolivia en Zenodo.
resource: /datasets/external_distributions_daily.csv
tags:
- dataset
- pypi
- zenodo
- downloads
- TLP:CLEAR
sources:
- id: dp-datasets
  resource: /datasets/datapackage.yaml
  title: Data Package de series y cortes estadísticos de datos-bo
- id: pypistats-api
  resource: https://pypistats.org/api/
  title: PyPI Stats API — Descargas diarias de paquetes Python
- id: zenodo-api
  resource: https://zenodo.org/api/records/22986311
  title: Zenodo REST API — Estadísticas del DOI 10.5281/zenodo.22986311
generated:
  by: antigravity/gemini-2.5-pro
  at: '2026-12-27T03:18:00Z'
status: draft
x-odkn:
  coverage:
    temporal:
      start: '2026-12-06'
      end: '2026-12-30'
      accrual_periodicity: P1D
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 7f8b470ac83af643ae81d342b2eb1090dd392741c7112eca65de920e8bd48d01
    standard: datapackage/2.0
  contracts:
  - path: /datasets/external_distributions_daily.schema.json
    sha256: bec4799f1602847efc57fb1223a99856f6c7bb9e5c68b5732331e32eda081473
    standard: tableschema/2.0
  distributions:
  - path: /datasets/external_distributions_daily.csv
    sha256: 188b8bb28e6575b628ea7419b7ee15c03ab34a02cb2ba3c52dc8232af6e3199c
    media_type: text/csv
  relations:
  - predicate: dct:spatial
    ref: https://www.wikidata.org/wiki/Q750
  - predicate: skos:relatedMatch
    ref: https://andreschirinos.com/datos-bo/
---

# Distribución Externa en PyPI y Zenodo

Complementa las métricas de GitHub registrando el uso programático y académico fuera de la plataforma de código fuente a grano `(metric_date, channel, asset_id)`.[^dp-datasets]

- **Canal `pypi` (`datos-bo` y `odkn`):** Descargas diarias reportadas por PyPI Stats distinguiendo `downloads_without_mirrors` (señal más limpia de instalaciones `pip`/`uv` reales) frente a `downloads_with_mirrors`.[^pypistats-api]
- **Canal `zenodo` (`zenodo:22986311`):** Cortes diarios acumulados de vistas totales, vistas únicas, descargas totales y descargas únicas del registro académico `10.5281/zenodo.22986311` (*DataMesh Bolivia: Hacia un Ecosistema de Datos Colaborativo y Abierto*).[^zenodo-api]

Al fusionarse en modo *append-only*, conserva la serie histórica de PyPI más allá de la ventana de 180 días de `pypistats.org` y construye la trayectoria diaria de Zenodo.

[^dp-datasets]: Frictionless Data Package 2.0 y Table Schema 2.0 de `external_distributions_daily.csv`.
[^pypistats-api]: API pública de PyPI Stats para descargas diarias con y sin mirrors.
[^zenodo-api]: Registro público en Zenodo del documento de referencia de DataMesh Bolivia.
