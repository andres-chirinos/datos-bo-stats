# `datos-bo-stats` — Observatorio de Uso y Adopción de Datos Bolivia (ODKN v0.4)

Paquete de conocimiento abierto (**OKF v0.3 / ODKN v0.4**) y pipeline automatizado que descubre y monitorea las estadísticas de uso de **todos los repositorios vinculados a [`andres-chirinos/datos-bo`](https://github.com/andres-chirinos/datos-bo)** para responder con evidencia auditable **cuánta gente usa el ecosistema**.

## ¿Qué repositorios rastrea?

El descubridor (`src/datos_bo_stats/discover.py`) lee automáticamente `datos-bo/bundles.yaml`, `datos-bo/config/portal.config.json` y `datos-bo/knowledge/bundles/*` y clasifica cada repositorio en 4 roles:

- **`core_hub` y `core_standard` (2):** `andres-chirinos/datos-bo` y `andres-chirinos/odkn`.
- **`external_bundle` (11):** Todos los bundles federados declarados en `bundles.yaml` (9 `active` + 2 `pending`: `obscd`, `inmobiliaria-bo`, `snis`, `ine-data`, `bo-comex`, `bo-combustible`, `geodatos`, `datos-abiertos-lapaz`, `ciencia`, `bcb-data`, `archivo-asamblea`).
- **`local_bundle_upstream` (17):** Repositorios fuente de GitHub referenciados por los bundles locales (`andres-chirinos/*`, `datosbolivia/*`, `mauforonda/*`, `sociedatos/*`).

Las redirecciones de GitHub (`andres-chirinos/monitorbolivia -> andres-chirinos/monitorbolivia-old`, `1:1`) y enlaces retirados (`mauforonda/indicadores_inflacion`, HTTP 404, `1:0`) se documentan explícitamente en `knowledge/crosswalks/repo_identificadores.csv` sin descartes silenciosos.

## ¿Cómo responde «cuánta gente usa esto»?

El observatorio separa cuatro dimensiones complementarias y **nunca almacena nombres de usuario personales en Git** (`TLP:CLEAR`, `L0`, `has_personal_data: false`):

1. **Alcance humano deduplicado en GitHub (`ecosystem_reach_snapshots.csv`):** Une stargazers, forkers, contribuidores y autores de issues/PRs a través de los 30 repositorios **sin contar dos veces a la misma persona**, excluyendo bots y aislando usuarios externos (`unique_external_actors_dedup`, además de usuarios recurrentes en 2+ y 3+ repositorios).
2. **Consumo técnico silencioso (`traffic_daily.csv` + `repo_metrics_snapshots.csv`):** Acumula diariamente vistas únicas y clones `git` únicos de GitHub Traffic API (superando el límite de retención de 14 días) junto con descargas acumuladas de assets de *releases*.
3. **Instalaciones de librerías Python en PyPI (`external_distributions_daily.csv`):** Descargas diarias de `datos-bo` y `odkn` con y sin *mirrors* (`pypistats.org`).
4. **Impacto académico en Zenodo (`external_distributions_daily.csv`):** Vistas únicas y descargas únicas del DOI `10.5281/zenodo.22986311`.

## Corte inicial (2026-12-27)

| Señal de uso / alcance | Valor inicial | Notas |
| :--- | ---: | :--- |
| Repositorios descubiertos / accesibles | 30 / 29 | 1 redirección `1:1`, 1 cuarentena `1:0` (HTTP 404) |
| Usuarios externos únicos deduplicados (cota inferior sin `/stargazers`) | 19 | 5 usuarios activos en 2+ repos; 4 en 3+ repos; 2 bots excluidos |
| Estrellas acumuladas (suma bruta) | 27 | `datosbolivia/elecciones2025` (11), `mauforonda/dolares` (10), etc. |
| Forks acumulados (suma bruta) | 15 | 13 forkers humanos únicos deduplicados |
| Descargas de assets en GitHub Releases | 263 | `datosbolivia/censos` (141), `mauforonda/bcb_semanal` (71), `odkn` (49), `datos-bo` (2) |
| Descargas PyPI sin *mirrors* (`datos-bo` / `odkn`) | 122 / 259 | 455 / 764 incluyendo *mirrors* |
| Zenodo DOI `10.5281/zenodo.22986311` | 22 vistas únicas / 19 descargas únicas | *DataMesh Bolivia: Hacia un Ecosistema de Datos Colaborativo y Abierto* |

> **Nota sobre GitHub Traffic API y Stargazers en GitHub Actions:** Al ejecutarse el flujo diario [`.github/workflows/collect-stats.yml`](.github/workflows/collect-stats.yml), `GITHUB_TOKEN` completa automáticamente los stargazers históricos fechados. Para activar además la captura diaria acumulativa de **vistas y clones** en todos tus repositorios propios de `andres-chirinos`, crea el secreto de repositorio **`GH_TRAFFIC_TOKEN`** con un *Fine-grained Personal Access Token* con permiso `Administration: Read` sobre tus repositorios de `datos-bo`.

## Uso rápido y consultas DuckDB

```bash
pip install -e ".[dev]"

# Ejecutar reporte resumido en consola
datos-bo-stats report

# Ejecutar pipeline completo (descubrimiento vía GitHub API + extracción + transformación + sincronización ODKN)
datos-bo-stats run-all --update-bundle

# Consultas analíticas listas en DuckDB
duckdb < src/datos_bo_stats/queries/resumen_uso_ecosistema.sql
duckdb < src/datos_bo_stats/queries/ranking_repositorios.sql
duckdb < src/datos_bo_stats/queries/crecimiento_mensual_y_canales.sql
```

## Validación estricta ODKN v0.4 / OKF v0.3

```bash
pytest -v
python3 /path/to/odkn/skills/okf-generate/scripts/validate.py --strict knowledge
odkn validate --check-crosswalk --strict --json knowledge   # debe imprimir []
odkn schema-index --check knowledge
odkn pack knowledge -o datos-bo-stats.tar.gz
odkn verify --all --min-trust discovery knowledge
```

## Registro en `datos-bo/bundles.yaml`

Una vez confirmado el commit SHA final en `main`, agrega esta entrada a `external:` en [`andres-chirinos/datos-bo/bundles.yaml`](https://github.com/andres-chirinos/datos-bo/blob/main/bundles.yaml):

```yaml
  - id: datos-bo-stats
    title: Observatorio de Estadísticas y Adopción de datos-bo
    repo: https://github.com/andres-chirinos/datos-bo-stats.git
    sha: "<40-char-commit-sha>"
    subpath: knowledge
    status: active
    max_size_mb: 50
    attributions:
      - name: Andres Chirinos
        role: curator
        uri: https://github.com/andres-chirinos/datos-bo-stats
    notes: Métricas longitudinales de adopción, alcance humano deduplicado, tráfico diario de GitHub, PyPI (datos-bo/odkn) y Zenodo del ecosistema datos-bo en formato ODKN v0.4.
```
