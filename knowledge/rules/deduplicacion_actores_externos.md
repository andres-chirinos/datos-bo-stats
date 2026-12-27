---
type: Rule
title: "Deduplicación de Actores Externos y Exclusión de Bots"
description: "Regla metodológica para estimar usuarios humanos externos únicos deduplicados a través de todos los repositorios de datos-bo sin almacenar datos personales."
tags:
  - rule
  - privacy
  - deduplication
  - adoption
  - "TLP:CLEAR"
sources:
  - id: transform-py
    resource: "https://github.com/andres-chirinos/datos-bo-stats/blob/main/src/datos_bo_stats/transform.py"
    title: "Pipeline de transformación y deduplicación de datos-bo-stats"
  - id: github-rest-api
    resource: "https://docs.github.com/en/rest/activity/starring"
    title: "GitHub REST API — Activity, Stargazers, Forks y Contributors"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:15:00Z"
status: draft
---

# Deduplicación de Actores Externos y Exclusión de Bots

Para responder con rigor **cuántas personas distintas** interactúan con el ecosistema `datos-bo` sin inflar el conteo por actividad repetida en múltiples repositorios ni por cuentas automatizadas, el pipeline aplica cuatro criterios determinísticos durante la transformación en memoria.[^transform-py]

1. **Unión deduplicada por alcance:** Un mismo usuario de GitHub que da estrella, hace fork, abre un issue/PR o contribuye en varios repositorios se cuenta exactamente **una vez** dentro de cada segmento (`ecosystem`, `ecosystem_role`, `owner`) en [Alcance Deduplicado del Ecosistema](../datasets/ecosystem_reach_snapshots.md).[^github-rest-api]
2. **Exclusión explícita de bots:** Toda cuenta cuyo tipo sea `Bot` o cuyo identificador termine en `[bot]`, `-bot` o corresponda a automatizaciones conocidas (`dependabot`, `renovate`, `github-actions`) se excluye de las métricas humanas y se contabiliza por separado en `bots_excluded_count`.
3. **Separación entre alcance total y alcance externo:** La métrica `unique_external_actors_dedup` excluye a la cuenta mantenedora principal (`andres-chirinos`) para aislar adopción comunitaria externa genuina; el total incluyendo mantenedores se preserva en `unique_actors_all_dedup`.
4. **Privacidad por diseño (`has_personal_data: false`):** Los nombres de usuario (`login`) se procesan únicamente en memoria y caché efímera excluida de Git; el bundle ODKN publica únicamente conteos agregados (`TLP:CLEAR`, nivel `L0`).

[^transform-py]: Implementación determinística de deduplicación y filtrado de bots en `src/datos_bo_stats/transform.py`.
[^github-rest-api]: Documentación oficial de endpoints públicos de GitHub REST API utilizados para extraer eventos de interacción.
