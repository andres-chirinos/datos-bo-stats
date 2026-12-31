---
type: Crosswalk
title: Crosswalk de Identificadores de Repositorios
description: Tabla XKOS de correspondencia entre identificadores declarados en datos-bo y repositorios canónicos vigentes
  en GitHub, incluyendo redirecciones 1:1 y cuarentenas 1:0.
resource: /crosswalks/repo_identificadores.csv
tags:
- crosswalk
- xkos
- github
- datos-bo
- TLP:CLEAR
sources:
- id: dp-crosswalks
  resource: /crosswalks/datapackage.yaml
  title: Data Package del Crosswalk de identificadores de repositorios
- id: regla-alias-404
  resource: /rules/resolucion_alias_y_404.md
  title: Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios
generated:
  by: antigravity/gemini-2.5-pro
  at: '2026-12-27T03:18:00Z'
status: draft
x-odkn:
  metadata:
  - path: /crosswalks/datapackage.yaml
    sha256: c7263249ba2622a2b2458c0b6a4618e77ab830a97265afd03eca7e03a4c5081c
    standard: datapackage/2.0
  contracts:
  - path: /crosswalks/repo_identificadores.schema.json
    sha256: 9aa6589d506f1d5e0a5a5074f1a15b97940696e2e71d540c2a0f65a5da2fbd2f
    standard: tableschema/2.0
  distributions:
  - path: /crosswalks/repo_identificadores.csv
    sha256: a97254ccf5c5d9c4dfac9a08dfcaae56cdd84e87ed44be9b628f382bde619549
    media_type: text/csv
  lineage:
  - relation: prov:used
    path: /classifications/repositorios_datos_bo.md
    title: Repositorios Canónicos del Ecosistema datos-bo (destino)
---

# Crosswalk de Identificadores de Repositorios

Correspondencia direccional (`declared_repo_id -> canonical repo_id`) que vincula cada repositorio descubierto en `andres-chirinos/datos-bo` con su identificador canónico en [Repositorios Canónicos del Ecosistema datos-bo](../classifications/repositorios_datos_bo.md).[^dp-crosswalks]

- **Identidad y redirecciones `1:1`:** Incluye tanto correspondencias exactas como redirecciones permanentes de GitHub (por ejemplo, `andres-chirinos/monitorbolivia` hacia `andres-chirinos/monitorbolivia-old`).[^regla-alias-404]
- **Cuarentena explícita `1:0`:** Registra referencias declaradas en bundles locales cuyo repositorio upstream devuelve `HTTP 404` (por ejemplo, `mauforonda/indicadores_inflacion` con `target_code` nulo) para preservar trazabilidad sin descartes silenciosos en cruces longitudinales.

Todas las anomalías están justificadas en [Resolución de Redirecciones 1:1 y Cuarentena 1:0 de Repositorios](../rules/resolucion_alias_y_404.md).

[^dp-crosswalks]: Data Package y Table Schema XKOS de `repo_identificadores.csv`.
[^regla-alias-404]: Regla de integridad que gobierna redirecciones `1:1` y cuarentenas `1:0`.
