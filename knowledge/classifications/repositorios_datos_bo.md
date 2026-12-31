---
type: Classification
title: Repositorios Canónicos del Ecosistema datos-bo
description: Directorio canónico de repositorios GitHub resolubles que conforman el ecosistema datos-bo y sus bundles federados.
resource: /classifications/repositorios_datos_bo.csv
tags:
- classification
- github
- datos-bo
- TLP:CLEAR
sources:
- id: dp-classifications
  resource: /classifications/datapackage.yaml
  title: Data Package de clasificaciones del observatorio datos-bo
- id: datos-bo-repo
  resource: https://github.com/andres-chirinos/datos-bo
  title: Catálogo abierto federado DataMesh Bolivia (datos-bo)
generated:
  by: antigravity/gemini-2.5-pro
  at: '2026-12-27T03:18:00Z'
status: draft
x-odkn:
  metadata:
  - path: /classifications/datapackage.yaml
    sha256: 9121021193aef992cca29851d067ffcd741fda08d0250f0d9d81d6b63b0632df
    standard: datapackage/2.0
  contracts:
  - path: /classifications/classification.schema.json
    sha256: 20e9b1d041a56702f16fc0d7f06921e2d0b96278306509e227617639dc06510d
    standard: tableschema/2.0
  distributions:
  - path: /classifications/repositorios_datos_bo.csv
    sha256: 994a0b640f7afcebe9e1816a11145580cc1c9c1606e6680c1dad06532e420a9c
    media_type: text/csv
  relations:
  - predicate: skos:broader
    path: /classifications/ecosystem_roles.md
---

# Repositorios Canónicos del Ecosistema datos-bo

Lista controlada de los identificadores `owner/repo` vigentes y resolubles en GitHub descubiertos automáticamente desde `andres-chirinos/datos-bo` (`bundles.yaml`, `knowledge/bundles/*` y núcleo `datos-bo`/`odkn`).[^datos-bo-repo]

Cada fila de `repositorios_datos_bo.csv` vincula su código canónico con su rol padre en [Roles del Ecosistema datos-bo](ecosystem_roles.md) y su fecha de creación en GitHub como inicio del intervalo `[valid_from, valid_to)`.[^dp-classifications]

Las referencias declaradas en `datos-bo` que hayan sido renombradas en GitHub o devuelvan `HTTP 404` se trazan de forma independiente mediante [Crosswalk de Identificadores de Repositorios](../crosswalks/repo_identificadores.md).

[^dp-classifications]: Frictionless Data Package 2.0 y Table Schema 2.0 de `repositorios_datos_bo.csv`.
[^datos-bo-repo]: Catálogo fuente `andres-chirinos/datos-bo` del cual se descubre el inventario de repositorios.
