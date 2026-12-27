---
type: Classification
title: Roles del Ecosistema datos-bo
description: Lista controlada de roles estructurales de los repositorios vinculados al ecosistema DataMesh Bolivia (datos-bo).
resource: /classifications/ecosystem_roles.csv
tags:
- classification
- datos-bo
- ecosystem
- TLP:CLEAR
sources:
- id: dp-classifications
  resource: /classifications/datapackage.yaml
  title: Data Package de clasificaciones del observatorio datos-bo
- id: datos-bo-bundles
  resource: https://github.com/andres-chirinos/datos-bo/blob/main/bundles.yaml
  title: Registro declarativo de federación externa de datos-bo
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
  - path: /classifications/ecosystem_roles.csv
    sha256: f33630e523af8c4f4c379e1eaf1460a3672695dc6c6537df2a91aa1a00deaf58
    media_type: text/csv
---

# Roles del Ecosistema datos-bo

Clasificación controlada de cuatro categorías estructurales que distingue el papel de cada repositorio dentro de DataMesh Bolivia (`core_hub`, `core_standard`, `external_bundle` y `local_bundle_upstream`).[^dp-classifications]

Esta taxonomía permite desagregar las métricas de adopción separando el núcleo técnico (`datos-bo` y `odkn`), los paquetes federados externos declarados en `bundles.yaml`[^datos-bo-bundles] y los repositorios fuente comunitarios referenciados desde los bundles locales.

Los códigos vigentes y sus intervalos de validez `[valid_from, valid_to)` residen exclusivamente en el activo tabular `ecosystem_roles.csv` bajo su contrato `classification.schema.json`. Para la definición semántica en datasets, ver [Rol en el Ecosistema datos-bo](../variables/ecosystem_role.md).

[^dp-classifications]: Frictionless Data Package 2.0 y Table Schema 2.0 de las clasificaciones controladas.
[^datos-bo-bundles]: Manifiesto declarativo `bundles.yaml` de `andres-chirinos/datos-bo`.
