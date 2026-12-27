---
type: Rule
title: "Retención de 14 Días y Acumulación Histórica de GitHub Traffic API"
description: "Regla operativa para capturar vistas y clones diarios de GitHub Traffic API sin pérdida histórica y con degradación transparente cuando falta token con alcance de administración."
tags:
  - rule
  - traffic-api
  - longitudinal
  - github-actions
  - "TLP:CLEAR"
sources:
  - id: github-traffic-docs
    resource: "https://docs.github.com/en/rest/metrics/traffic"
    title: "GitHub REST API — Repository Traffic (views y clones)"
  - id: workflow-daily
    resource: "https://github.com/andres-chirinos/datos-bo-stats/blob/main/.github/workflows/collect-stats.yml"
    title: "Flujo diario GitHub Actions de recolección de estadísticas"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:15:00Z"
status: draft
---

# Retención de 14 Días y Acumulación Histórica de GitHub Traffic API

GitHub Traffic API ofrece los dos indicadores más directos de consumo silencioso de datos —**vistas de página únicas** y **clones `git` únicos**—, pero impone dos restricciones estructurales que condicionan el análisis longitudinal en [Tráfico Diario de Repositorios](../datasets/traffic_daily.md):[^github-traffic-docs]

1. **Ventana deslizante de 14 días:** GitHub solo conserva los últimos 14 días de tráfico. Para construir una serie histórica permanente, el flujo automatizado diario ejecuta una fusión *append-only* por `(traffic_date, repo_id)` que nunca sobrescribe un día válido (`access_status = "ok"`) con valores nulos.[^workflow-daily]
2. **Restricción de permisos (`push`/`administration:read`):** El `GITHUB_TOKEN` predeterminado de Actions solo tiene permiso sobre el propio repositorio y nunca puede leer tráfico de otros repositorios ni de cuentas de terceros (`datosbolivia`, `mauforonda`, `sociedatos`).
   - Configurar el secreto `GH_TRAFFIC_TOKEN` (Fine-grained PAT con `Administration: Read` sobre los repositorios de `andres-chirinos`) habilita la captura automática diaria de vistas y clones para todos los repositorios propios.
   - Cuando el token carece de alcance o el repositorio pertenece a un tercero, las columnas numéricas permanecen nulas y `access_status` registra explícitamente `forbidden_token_scope` o `forbidden_external_owner` (cero descartes silenciosos y cero ceros fabricados).
3. **Advertencia de agregación sobre `views_unique` y `clones_unique`:** Los conteos únicos diarios son deduplicados *por día* por GitHub; sumarlos a lo largo de varios días produce *persona-días únicos*, no personas únicas del periodo completo.

[^github-traffic-docs]: Especificación oficial de GitHub REST API para endpoints `/traffic/views` y `/traffic/clones`.
[^workflow-daily]: Automatización diaria en `.github/workflows/collect-stats.yml` para persistir la ventana deslizante de 14 días.
