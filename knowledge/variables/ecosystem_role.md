---
type: Variable
title: "Rol en el Ecosistema datos-bo"
description: "Variable categórica controlada que clasifica cada repositorio según su rol estructural en DataMesh Bolivia."
resource: "/datasets/datapackage.yaml#repo_metrics_snapshots/ecosystem_role"
tags:
  - variable
  - taxonomy
  - datos-bo
  - "TLP:CLEAR"
sources:
  - id: dp-datasets
    resource: "/datasets/datapackage.yaml"
    title: "Data Package de series y cortes estadísticos de datos-bo"
  - id: cls-roles
    resource: "/classifications/ecosystem_roles.md"
    title: "Roles del Ecosistema datos-bo"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:20:00Z"
status: draft
x-odkn:
  relations:
    - predicate: dct:conformsTo
      path: /classifications/ecosystem_roles.md
    - predicate: skos:exactMatch
      path: /classifications/ecosystem_roles.md
---

# Rol en el Ecosistema datos-bo

Columna categórica `ecosystem_role` compartida por [Cortes de Métricas por Repositorio](../datasets/repo_metrics_snapshots.md), [Eventos Diarios de Interacción Histórica](../datasets/engagement_events_daily.md) y [Tráfico Diario de Repositorios](../datasets/traffic_daily.md).[^dp-datasets]

Admite exclusivamente los cuatro códigos controlados definidos en [Roles del Ecosistema datos-bo](../classifications/ecosystem_roles.md) (`core_hub`, `core_standard`, `external_bundle`, `local_bundle_upstream`), habilitando cruces y segmentaciones limpias en modo `strict`.[^cls-roles]

[^dp-datasets]: Definición física y restricción `enum` en `datasets/datapackage.yaml` y sus contratos Table Schema 2.0.
[^cls-roles]: Clasificación controlada `ecosystem_roles.csv`.
