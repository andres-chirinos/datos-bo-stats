---
type: Variable
title: "Actores Externos Únicos"
description: "Indicador de alcance humano comunitario deduplicado por repositorio excluyendo cuentas bot y el mantenedor principal."
resource: "/datasets/datapackage.yaml#repo_metrics_snapshots/unique_external_actors"
tags:
  - variable
  - adoption
  - metric
  - "TLP:CLEAR"
sources:
  - id: dp-datasets
    resource: "/datasets/datapackage.yaml"
    title: "Data Package de series y cortes estadísticos de datos-bo"
  - id: regla-dedup
    resource: "/rules/deduplicacion_actores_externos.md"
    title: "Deduplicación de Actores Externos y Exclusión de Bots"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:20:00Z"
status: draft
---

# Actores Externos Únicos

Mide la cantidad de cuentas humanas distintas de GitHub (excluyendo bots y al mantenedor principal `andres-chirinos`) que han dado estrella, hecho fork, contribuido commits o abierto issues/PRs en un repositorio específico de [Cortes de Métricas por Repositorio](../datasets/repo_metrics_snapshots.md).[^dp-datasets]

## Rationale / Caveats

- **No aditividad entre repositorios:** No debe sumarse `unique_external_actors` a través de múltiples filas de repositorios porque una misma persona puede interactuar con varios repositorios. Para el total sin doble conteo del ecosistema o por segmento, consultar `unique_external_actors_dedup` en [Alcance Deduplicado del Ecosistema](../datasets/ecosystem_reach_snapshots.md).[^regla-dedup]
- **Cota inferior de adopción:** Usuarios que consumen datos anónimamente vía `git clone`, descargas directas de CSV/Parquet, portal web, `pip install datos-bo` o Zenodo no aparecen en esta métrica y se miden en [Tráfico Diario de Repositorios](../datasets/traffic_daily.md) y [Distribución Externa en PyPI y Zenodo](../datasets/external_distributions_daily.md).
- **Dependencia de alcance de token:** Si `stargazers_access_status != "ok"`, la métrica refleja únicamente forkers, contribuidores y autores de issues/PRs hasta que se ejecute con un token con permiso sobre `/stargazers`.

[^dp-datasets]: Contrato tabular `repo_metrics_snapshots.schema.json` en `datasets/datapackage.yaml`.
[^regla-dedup]: Regla metodológica de deduplicación de actores externos y exclusión de bots.
