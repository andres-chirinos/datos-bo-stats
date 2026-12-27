---
type: Variable
title: "Identificador Canónico de Repositorio"
description: "Variable clave Contract-First enlazada a la clasificación oficial de repositorios canónicos del ecosistema datos-bo."
resource: "/datasets/datapackage.yaml#repo_metrics_snapshots/repo_id"
tags:
  - variable
  - identifier
  - github
  - "TLP:CLEAR"
sources:
  - id: dp-datasets
    resource: "/datasets/datapackage.yaml"
    title: "Data Package de series y cortes estadísticos de datos-bo"
  - id: regla-alias-404
    resource: "/rules/resolucion_alias_y_404.md"
    title: "Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:20:00Z"
status: draft
x-odkn:
  relations:
    - predicate: dct:conformsTo
      path: /classifications/repositorios_datos_bo.md
    - predicate: skos:exactMatch
      path: /classifications/repositorios_datos_bo.md
---

# Identificador Canónico de Repositorio

Columna `repo_id` vinculada al contrato tabular de [Cortes de Métricas por Repositorio](../datasets/repo_metrics_snapshots.md) y compartida con [Eventos Diarios de Interacción Histórica](../datasets/engagement_events_daily.md) y [Tráfico Diario de Repositorios](../datasets/traffic_daily.md).[^dp-datasets]

Almacena el identificador `owner/repo` vigente resuelto por GitHub API, conforme en modo `strict` (`skos:exactMatch`) con [Repositorios Canónicos del Ecosistema datos-bo](../classifications/repositorios_datos_bo.md).

Cuando un repositorio declarado en `datos-bo` devuelve `HTTP 404`, `repo_id` permanece nulo mientras `declared_repo_id` conserva la referencia original para auditoría y trazabilidad `1:0` mediante [Crosswalk de Identificadores de Repositorios](../crosswalks/repo_identificadores.md) y [Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios](../rules/resolucion_alias_y_404.md).[^regla-alias-404]

[^dp-datasets]: Definición física del campo `repo_id` en `datasets/datapackage.yaml` y `repo_metrics_snapshots.schema.json`.
[^regla-alias-404]: Regla de trazabilidad para redirecciones `1:1` y cuarentenas `1:0`.
