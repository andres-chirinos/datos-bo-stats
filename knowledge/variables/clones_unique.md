---
type: Variable
title: "Clonadores Únicos Diarios"
description: "Indicador de consumo técnico diario proveniente de GitHub Traffic API con advertencias de ventana de 14 días y agregación temporal."
resource: "/datasets/datapackage.yaml#traffic_daily/clones_unique"
tags:
  - variable
  - traffic
  - clones
  - "TLP:CLEAR"
sources:
  - id: dp-datasets
    resource: "/datasets/datapackage.yaml"
    title: "Data Package de series y cortes estadísticos de datos-bo"
  - id: regla-traffic
    resource: "/rules/retencion_traffic_14d.md"
    title: "Retención de 14 Días y Acumulación Histórica de GitHub Traffic API"
generated:
  by: "antigravity/gemini-2.5-pro"
  at: "2026-12-27T03:20:00Z"
status: draft
---

# Clonadores Únicos Diarios

Mide la cantidad de clientes/usuarios únicos que clonaron el repositorio vía `git clone` en una fecha UTC específica dentro de [Tráfico Diario de Repositorios](../datasets/traffic_daily.md).[^dp-datasets]

## Rationale / Caveats

- **Señal de consumo activo:** A diferencia de las vistas o estrellas, los clones reflejan descarga real de código o archivos de datos (investigadores, scripts ETL, flujos `odkn` o CI).
- **No aditividad longitudinal estricta:** GitHub deduplica `clones_unique` dentro de cada día UTC; sumar valores de varios días estima *clonadores-día únicos*, no personas únicas del mes.[^regla-traffic]
- **Cobertura condicional:** Requiere permiso `push`/`Administration: Read` (`GH_TRAFFIC_TOKEN`); los repositorios de terceros (`datosbolivia`, `mauforonda`, `sociedatos`) siempre registrarán `access_status = "forbidden_external_owner"` y valor nulo.

[^dp-datasets]: Contrato tabular `traffic_daily.schema.json` en `datasets/datapackage.yaml`.
[^regla-traffic]: Regla operativa de retención de 14 días y permisos de GitHub Traffic API.
