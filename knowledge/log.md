# Registro de Cambios (Log)

## 2026-12-27

- Creación inicial del paquete ODKN v0.4 / OKF v0.3 `datos-bo-stats` con descubrimiento automático sobre `andres-chirinos/datos-bo` (30 repositorios descubiertos: 2 núcleo, 11 bundles federados externos y 17 repositorios upstream de bundles locales).
- Captura inicial en vivo de métricas públicas de GitHub (29 repositorios accesibles, 1 redirección `1:1` de `andres-chirinos/monitorbolivia` hacia `andres-chirinos/monitorbolivia-old`, 1 referencia en cuarentena `1:0` por HTTP 404 `mauforonda/indicadores_inflacion`), descargas de PyPI (`datos-bo` y `odkn`) y estadísticas del DOI en Zenodo (`10.5281/zenodo.22986311`).
- Generación de contratos Frictionless Table Schema 2.0, sidecars `.odkn/access/` (v0.4), `.odkn/policy/` (v0.3, `TLP:CLEAR`, `L0`, `has_personal_data: false`) y perfiles de deriva `.odkn/drift/`.
- Todos los conceptos se publican inicialmente con `status: draft` sin `verified[]` para revisión humana y firma criptográfica Ed25519 posterior (`odkn sign`).
