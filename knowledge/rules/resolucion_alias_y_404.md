---
type: Rule
title: "Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios"
description: "Regla de integridad para mapear repositorios renombrados en GitHub y poner en cuarentena explícita referencias HTTP 404 sin descartes silenciosos."
tags:
  - rule
  - crosswalk
  - data-quality
  - quarantine
  - "TLP:CLEAR"
sources:
  - id: datos-bo-repo
    resource: "https://github.com/andres-chirinos/datos-bo"
    title: "Catálogo DataMesh Bolivia (bundles.yaml y knowledge/bundles/*)"
  - id: github-repos-api
    resource: "https://docs.github.com/en/rest/repos/repos"
    title: "GitHub REST API — Repositories (redirecciones y códigos HTTP)"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:15:00Z"
status: draft
---

# Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios

Al descubrir automáticamente repositorios declarados en `datos-bo` (`bundles.yaml` y referencias en `knowledge/bundles/*`), pueden existir repositorios renombrados o retirados en GitHub.[^datos-bo-repo] Esta regla prohíbe descartes silenciosos y exige trazabilidad explícita mediante [Crosswalk de Identificadores de Repositorios](../crosswalks/repo_identificadores.md):

1. **Redirección GitHub (`1:1`):** Cuando `GET /repos/{owner}/{repo}` responde con un `full_name` distinto al declarado (por ejemplo, `andres-chirinos/monitorbolivia` redirigido a `andres-chirinos/monitorbolivia-old`), se conserva el identificador original en `declared_repo_id`, se asigna el identificador vigente en `repo_id`, se marca `extraction_status = "redirected"` y se registra el puente `1:1` en el crosswalk.[^github-repos-api]
2. **Referencia no disponible (`1:0`):** Cuando GitHub devuelve `HTTP 404` (por ejemplo, `mauforonda/indicadores_inflacion`), la fila **nunca se elimina** de [Cortes de Métricas por Repositorio](../datasets/repo_metrics_snapshots.md): se preserva con `repo_id` nulo, `extraction_status = "not_found"` y una entrada explícita `cardinality = "1:0"` (`target_code` nulo) en el crosswalk.
3. **Disciplina de cruces `strict`:** Toda consulta que una snapshots por identificador declarado contra la clasificación canónica [Repositorios del Ecosistema datos-bo](../classifications/repositorios_datos_bo.md) debe usar `LEFT JOIN` para preservar explícitamente los registros `1:0`.

[^datos-bo-repo]: Registro declarativo de bundles externos y referencias upstream en `andres-chirinos/datos-bo`.
[^github-repos-api]: Comportamiento oficial de redirecciones permanentes y respuestas 404 en GitHub REST API.
