"""CLI for datos-bo-stats: discover, extract, transform, build-bundle, and report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb

from .discover import discover_from_github, discover_from_local
from .extract import run_extraction
from .github_client import GitHubApiClient
from .transform import run_transform


def _repo_root(arg_root: str | None) -> Path:
    return Path(arg_root).resolve() if arg_root else Path.cwd().resolve()


def cmd_extract(args: argparse.Namespace) -> None:
    root = _repo_root(args.root)
    gh = GitHubApiClient(delay_seconds=args.delay)
    if args.datos_bo_path:
        discovery = discover_from_local(Path(args.datos_bo_path).resolve())
    else:
        discovery = discover_from_github(gh)
    cache_path = run_extraction(discovery, gh, root / "data" / "raw")
    print(f"Extraction complete: {len(discovery.repositories)} repos -> {cache_path}")


def cmd_transform(args: argparse.Namespace) -> None:
    root = _repo_root(args.root)
    snapshot_path = Path(args.snapshot).resolve() if args.snapshot else (root / "data" / "raw" / "cache" / "latest_snapshot.json")
    report = run_transform(
        snapshot_path=snapshot_path,
        knowledge_dir=root / "knowledge",
        reference_dir=root / "data" / "reference",
        processed_dir=root / "data" / "processed",
    )
    print(json.dumps(report["ecosystem_summary"], indent=2, ensure_ascii=False))


def cmd_report(args: argparse.Namespace) -> None:
    root = _repo_root(args.root)
    ds = root / "knowledge" / "datasets"
    con = duckdb.connect()
    print("=== ALCANCE DEDUPLICADO DEL ECOSISTEMA (última fecha) ===")
    rows = con.execute(
        f"""
        WITH latest AS (
            SELECT MAX(snapshot_date) AS d
            FROM read_csv('{ds / "ecosystem_reach_snapshots.csv"}', all_varchar=true)
        )
        SELECT scope_type, scope_code, repos_available, stars_sum, forks_sum,
               unique_actors_all_dedup, unique_external_actors_dedup,
               multi_repo_external_actors_2plus, release_downloads_sum
        FROM read_csv('{ds / "ecosystem_reach_snapshots.csv"}', all_varchar=true) r
        JOIN latest l ON r.snapshot_date = l.d
        ORDER BY scope_type, CAST(unique_external_actors_dedup AS INTEGER) DESC
        """
    ).fetchall()
    for row in rows:
        print(" | ".join(str(x) for x in row))

    print("\n=== TOP REPOSITORIOS POR ACTORES EXTERNOS ÚNICOS ===")
    top_repos = con.execute(
        f"""
        WITH latest AS (
            SELECT MAX(snapshot_date) AS d
            FROM read_csv('{ds / "repo_metrics_snapshots.csv"}', all_varchar=true)
        )
        SELECT COALESCE(NULLIF(repo_id, ''), declared_repo_id) AS repo,
               ecosystem_role, extraction_status,
               stars_total, forks_total, unique_external_actors, release_downloads_total
        FROM read_csv('{ds / "repo_metrics_snapshots.csv"}', all_varchar=true) r
        JOIN latest l ON r.snapshot_date = l.d
        ORDER BY TRY_CAST(unique_external_actors AS INTEGER) DESC NULLS LAST,
                 TRY_CAST(stars_total AS INTEGER) DESC NULLS LAST
        LIMIT 15
        """
    ).fetchall()
    for row in top_repos:
        print(" | ".join(str(x) for x in row))

    print("\n=== DISTRIBUCIÓN EXTERNA (PyPI & Zenodo) ===")
    ext_rows = con.execute(
        f"""
        SELECT channel, asset_id, MAX(version_or_doi) AS ver_doi,
               COUNT(*) AS days_recorded,
               SUM(TRY_CAST(downloads_without_mirrors AS BIGINT)) AS downloads_sum,
               MAX(TRY_CAST(views_unique AS BIGINT)) AS max_unique_views,
               MAX(TRY_CAST(downloads_unique AS BIGINT)) AS max_unique_downloads
        FROM read_csv('{ds / "external_distributions_daily.csv"}', all_varchar=true)
        GROUP BY channel, asset_id
        ORDER BY channel, asset_id
        """
    ).fetchall()
    for row in ext_rows:
        print(" | ".join(str(x) for x in row))


def cmd_run_all(args: argparse.Namespace) -> None:
    cmd_extract(args)
    args.snapshot = None
    cmd_transform(args)
    if getattr(args, "update_bundle", False):
        from .build_bundle import sync_bundle_metadata

        sync_bundle_metadata(_repo_root(args.root))
    cmd_report(args)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="datos-bo-stats", description="Extractor y constructor ODKN de estadísticas de datos-bo")
    parser.add_argument("--root", default=None, help="Raíz del repositorio datos-bo-stats")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ext = sub.add_parser("extract", help="Descubrir repos de datos-bo y extraer métricas en vivo")
    p_ext.add_argument("--datos-bo-path", default=None, help="Ruta local a un checkout de datos-bo (si se omite usa GitHub API)")
    p_ext.add_argument("--delay", type=float, default=0.25, help="Pausa entre llamadas HTTP (segundos)")
    p_ext.set_defaults(func=cmd_extract)

    p_tr = sub.add_parser("transform", help="Transformar snapshot crudo en CSVs, Parquet y reporte de reconciliación")
    p_tr.add_argument("--snapshot", default=None, help="Ruta al snapshot JSON crudo")
    p_tr.set_defaults(func=cmd_transform)

    p_rep = sub.add_parser("report", help="Imprimir resumen de adopción y alcance con DuckDB")
    p_rep.set_defaults(func=cmd_report)

    p_all = sub.add_parser("run-all", help="Ejecutar extract + transform (+ build-bundle opcional) + report")
    p_all.add_argument("--datos-bo-path", default=None, help="Ruta local a un checkout de datos-bo")
    p_all.add_argument("--delay", type=float, default=0.25, help="Pausa entre llamadas HTTP (segundos)")
    p_all.add_argument("--update-bundle", action="store_true", help="Actualizar hashes SHA-256, cobertura y sidecars ODKN")
    p_all.set_defaults(func=cmd_run_all)

    p_sync = sub.add_parser("sync-bundle", help="Recalcular SHA-256, cobertura temporal y sidecars .odkn")
    p_sync.set_defaults(func=lambda a: __import__("datos_bo_stats.build_bundle", fromlist=["sync_bundle_metadata"]).sync_bundle_metadata(_repo_root(a.root)))

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
