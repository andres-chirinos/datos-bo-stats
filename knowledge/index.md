---
okf_version: "0.3"
title: "Observatorio de Estadísticas y Adopción de datos-bo"
description: "Paquete ODKN v0.4 autoexplicativo que rastrea métricas de uso, alcance humano deduplicado, tráfico diario y descargas en GitHub, PyPI y Zenodo de todos los repositorios que integran DataMesh Bolivia (datos-bo)."
license: "CC-BY-4.0"
x-odkn:
  base_uri: https://datos.bo/odkn/datos-bo-stats/
  tlp_ceiling: TLP:CLEAR
  prefixes:
    dct: http://purl.org/dc/terms/
    dcat: http://www.w3.org/ns/dcat#
    skos: http://www.w3.org/2004/02/skos/core#
    datos-bo: https://andreschirinos.com/datos-bo/
    odkn: https://odkn.org/
  type_map:
    Classification: data
    Crosswalk: data
---

# Observatorio de Estadísticas y Adopción de datos-bo

Paquete de conocimiento abierto (**OKF v0.3 / ODKN v0.4**) diseñado para responder de forma auditable **cuántas personas usan el ecosistema `datos-bo`**, combinando métricas públicas deduplicadas de GitHub, acumulación diaria de GitHub Traffic API (vistas y clones), descargas de paquetes en PyPI (`datos-bo`, `odkn`) y métricas del DOI en Zenodo (`10.5281/zenodo.22986311`).

## Conjuntos de Datos
* [Cortes de Métricas por Repositorio](datasets/repo_metrics_snapshots.md) - Cortes diarios por repositorio de métricas públicas de GitHub, actores externos únicos, descargas de releases y tráfico en ventana de 14 días.
* [Alcance Deduplicado del Ecosistema](datasets/ecosystem_reach_snapshots.md) - Serie diaria de usuarios humanos únicos deduplicados a través de todos los repositorios de datos-bo por ecosistema, rol y propietario.
* [Eventos Diarios de Interacción Histórica](datasets/engagement_events_daily.md) - Serie diaria histórica de nuevas estrellas y forks humanos acumulados por repositorio desde su creación.
* [Tráfico Diario de Repositorios](datasets/traffic_daily.md) - Serie longitudinal acumulativa de vistas y clones diarios de GitHub Traffic API con trazabilidad explícita del estado de acceso.
* [Distribución Externa en PyPI y Zenodo](datasets/external_distributions_daily.md) - Serie diaria de descargas de paquetes Python (datos-bo y odkn) en PyPI y vistas/descargas del DOI de DataMesh Bolivia en Zenodo.

## Clasificaciones y Correspondencias
* [Roles del Ecosistema datos-bo](classifications/ecosystem_roles.md) - Lista controlada de roles estructurales de los repositorios vinculados al ecosistema DataMesh Bolivia (datos-bo).
* [Repositorios Canónicos del Ecosistema datos-bo](classifications/repositorios_datos_bo.md) - Directorio canónico de repositorios GitHub resolubles que conforman el ecosistema datos-bo y sus bundles federados.
* [Crosswalk de Identificadores de Repositorios](crosswalks/repo_identificadores.md) - Tabla XKOS de correspondencia entre identificadores declarados en datos-bo y repositorios canónicos vigentes en GitHub, incluyendo redirecciones 1:1 y cuarentenas 1:0.

## Variables Clave
* [Identificador Canónico de Repositorio](variables/repo_id.md) - Variable clave Contract-First enlazada a la clasificación oficial de repositorios canónicos del ecosistema datos-bo.
* [Rol en el Ecosistema datos-bo](variables/ecosystem_role.md) - Variable categórica controlada que clasifica cada repositorio según su rol estructural en DataMesh Bolivia.
* [Actores Externos Únicos](variables/unique_external_actors.md) - Indicador de alcance humano comunitario deduplicado por repositorio excluyendo cuentas bot y el mantenedor principal.
* [Clonadores Únicos Diarios](variables/clones_unique.md) - Indicador de consumo técnico diario proveniente de GitHub Traffic API con advertencias de ventana de 14 días y agregación temporal.

## Reglas Metodológicas
* [Deduplicación de Actores Externos y Exclusión de Bots](rules/deduplicacion_actores_externos.md) - Regla metodológica para estimar usuarios humanos externos únicos deduplicados a través de todos los repositorios de datos-bo sin almacenar datos personales.
* [Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios](rules/resolucion_alias_y_404.md) - Regla de integridad para mapear repositorios renombrados en GitHub y poner en cuarentena explícita referencias HTTP 404 sin descartes silenciosos.
* [Retención de 14 Días y Acumulación Histórica de GitHub Traffic API](rules/retencion_traffic_14d.md) - Regla operativa para capturar vistas y clones diarios de GitHub Traffic API sin pérdida histórica y con degradación transparente cuando falta token con alcance de administración.
