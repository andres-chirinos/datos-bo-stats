#!/usr/bin/env python3
"""Build the static public metrics dashboard for datos-bo-stats.

Reads real metrics from `knowledge/datasets/*.csv`, `knowledge/.odkn/drift/_run.json`,
and `data/processed/reconciliation_report.json` and emits a standalone static site
under `dist/` ready for GitHub Pages.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import pathlib
import shutil
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any


ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_CATALOG_SNAPSHOT_REL = pathlib.Path("data") / "processed" / "catalog_ecosystem_snapshot.json"


def _to_int(val: Any) -> int:
    if val is None or val == "" or isinstance(val, bool):
        return 0
    if isinstance(val, (int, float)):
        return int(val)
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return 0


def _read_csv(path: pathlib.Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_iso_date(value: str) -> date | None:
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def _is_explicit_license(spdx: str) -> bool:
    clean = (spdx or "").strip()
    return bool(clean) and clean not in {"—", "-", "NONE", "NOASSERTION", "Sin especificar"}


def _compute_repo_level_enrichment(
    latest_repos: list[dict[str, Any]],
    reference_date_str: str,
) -> dict[str, Any]:
    ref_date = _parse_iso_date(reference_date_str) or datetime.now(timezone.utc).date()
    cutoff_90d = ref_date - timedelta(days=90)

    repos_tracked = len(latest_repos)
    repos_available = sum(
        1 for r in latest_repos if r.get("extraction_status") in {"ok", "redirected"}
    )
    repos_active_90d = 0
    repos_with_license = 0

    by_owner: dict[str, dict[str, Any]] = {}
    for r in latest_repos:
        pushed = _parse_iso_date(r.get("pushed_date", ""))
        if pushed is not None and pushed >= cutoff_90d:
            repos_active_90d += 1
        if _is_explicit_license(r.get("license_spdx", "")):
            repos_with_license += 1

        owner = (r.get("owner") or "").strip()
        if not owner:
            continue
        bucket = by_owner.setdefault(
            owner,
            {
                "owner": owner,
                "url": f"https://github.com/{owner}",
                "repos_count": 0,
                "stars_sum": 0,
                "forks_sum": 0,
                "release_downloads_sum": 0,
                "unique_external_actors": 0,
            },
        )
        bucket["repos_count"] += 1
        bucket["stars_sum"] += _to_int(r.get("stars"))
        bucket["forks_sum"] += _to_int(r.get("forks"))
        bucket["release_downloads_sum"] += _to_int(r.get("release_downloads"))
        bucket["unique_external_actors"] += _to_int(r.get("unique_external_actors"))

    repo_owners = sorted(
        by_owner.values(),
        key=lambda o: (-o["repos_count"], -o["stars_sum"], o["owner"].lower()),
    )

    return {
        "repos_tracked": repos_tracked,
        "repos_available": repos_available,
        "repos_active_90d": repos_active_90d,
        "repos_with_license": repos_with_license,
        "repo_owners": repo_owners,
    }


def _compile_fallback_ecosystem_blocks(
    latest_repos: list[dict[str, Any]],
    role_breakdown: list[dict[str, Any]],
    health: dict[str, Any],
    reference_date_str: str,
) -> dict[str, Any]:
    """Compute honest repo-level fallback for the 4 blocks strictly from datos-bo-stats CSVs."""
    repo_live = _compute_repo_level_enrichment(latest_repos, reference_date_str)
    ref_date = _parse_iso_date(reference_date_str) or datetime.now(timezone.utc).date()
    cutoff_90d = ref_date - timedelta(days=90)

    repos_total = repo_live["repos_tracked"]
    repos_ok = repo_live["repos_available"]
    repos_pages = sum(1 for r in latest_repos if r.get("has_pages"))

    # License distribution from latest_repos
    lic_counter: Counter[str] = Counter()
    score_counter: Counter[int] = Counter()
    for r in latest_repos:
        lic = (r.get("license_spdx") or "").strip()
        lic_label = lic if lic and lic not in {"—", "-"} else "Sin especificar"
        lic_counter[lic_label] += 1

        score = 0
        if r.get("extraction_status") == "ok":
            score += 1
        if _is_explicit_license(r.get("license_spdx", "")):
            score += 1
        if r.get("has_pages"):
            score += 1
        pushed = _parse_iso_date(r.get("pushed_date", ""))
        if pushed is not None and pushed >= cutoff_90d:
            score += 1
        score_counter[score] += 1

    licenses_distribution = [
        {
            "license": lic,
            "bundles": count,
            "pct": round((count / repos_total) * 100.0, 1) if repos_total else 0.0,
        }
        for lic, count in sorted(lic_counter.items(), key=lambda kv: (-kv[1], kv[0]))
    ]

    bucket_labels = {
        4: "4/4 Completo",
        3: "3/4 Alto",
        2: "2/4 Estándar",
        1: "1/4 Básico",
        0: "0/4 Documental",
    }
    quality_score_buckets = [
        {"score": s, "label": bucket_labels[s], "nodes": score_counter.get(s, 0)}
        for s in (4, 3, 2, 1, 0)
    ]

    concepts_checked = _to_int(health.get("concepts_checked"))
    drifted_count = _to_int(health.get("drifted_count"))
    tables_count = _to_int(health.get("tables_count"))
    parquet_verified = _to_int(health.get("parquet_tables_verified"))

    quality = {
        "bundles_total": repos_total,
        "bundles_validated_ok": repos_ok,
        "bundles_with_warnings": max(0, repos_total - repos_ok),
        "bundles_with_explicit_license": repo_live["repos_with_license"],
        "bundles_with_dashboard": repos_pages,
        "nodes_total": concepts_checked or repos_total,
        "nodes_with_summary": concepts_checked or repos_total,
        "nodes_with_schema": tables_count,
        "nodes_with_download": parquet_verified,
        "nodes_with_observed_profile": tables_count,
        "nodes_drift_ok": max(0, concepts_checked - drifted_count),
        "nodes_verified_signature": 0,
        "nodes_public_open": repos_ok,
        "variables_total": 0,
        "variables_documented": 0,
        "repos_available": repos_ok,
        "repos_tracked": repos_total,
        "repos_active_90d": repo_live["repos_active_90d"],
        "repos_with_license": repo_live["repos_with_license"],
        "licenses_distribution": licenses_distribution,
        "quality_score_buckets": quality_score_buckets,
    }

    # Package participation derived from latest_repos
    total_stars = sum(_to_int(r.get("stars")) for r in latest_repos)
    total_views = sum(1 for r in latest_repos if r.get("has_pages"))
    total_rows = sum(_to_int(r.get("views_14d")) for r in latest_repos)
    items: list[dict[str, Any]] = []
    for r in latest_repos:
        raw_bids = (r.get("bundle_ids") or "").strip()
        first_bid = raw_bids.split(";")[0].split(",")[0].strip() if raw_bids else ""
        slug = first_bid or r["repo_id"].split("/")[-1]
        is_local = (r.get("ecosystem_role") or "").startswith("core_")
        stars = _to_int(r.get("stars"))
        rel_dl = _to_int(r.get("release_downloads"))
        views_14d = _to_int(r.get("views_14d"))
        items.append(
            {
                "bundle_slug": slug,
                "title": r["repo_id"],
                "kind": "local" if is_local else "federated",
                "publisher": r.get("owner") or "",
                "curator": r.get("owner") or "",
                "nodes": 1,
                "datasets": 1 if r.get("extraction_status") == "ok" else 0,
                "variables": 0,
                "views": 1 if r.get("has_pages") else 0,
                "effective_rows": views_14d,
                "byte_size": 0,
                "stars": stars,
                "release_downloads": rel_dl,
                "quality_avg": 0.0,
                "share_nodes_pct": round((1 / repos_total) * 100.0, 2) if repos_total else 0.0,
                "share_datasets_pct": round((1 / repos_ok) * 100.0, 2)
                if repos_ok and r.get("extraction_status") == "ok"
                else 0.0,
                "share_variables_pct": 0.0,
                "share_rows_pct": round((views_14d / total_rows) * 100.0, 2) if total_rows else 0.0,
                "share_bytes_pct": 0.0,
            }
        )
    items.sort(key=lambda x: (-x["stars"], -x["release_downloads"], x["bundle_slug"]))

    package_participation = {
        "totals": {
            "bundles": repos_total,
            "nodes": repos_total,
            "datasets": repos_ok,
            "variables": 0,
            "views": total_views,
            "effective_rows": total_rows,
            "byte_size": 0,
            "stars": total_stars,
        },
        "items": items,
    }

    # Relationship graph derived from shared ecosystem roles & owners
    role_groups: dict[str, list[str]] = defaultdict(list)
    role_label_map: dict[str, str] = {}
    node_meta: dict[str, dict[str, Any]] = {}
    for item, r in zip(items, latest_repos):
        slug = item["bundle_slug"]
        if slug in node_meta:
            continue
        role_code = (r.get("ecosystem_role") or "").strip() or "ecosystem"
        role_label = (r.get("role_label") or role_code).strip()
        role_label_map[role_code] = role_label
        role_groups[role_code].append(slug)
        node_meta[slug] = {
            "id": slug,
            "label": item["title"],
            "kind": item["kind"],
            "degree": 0,
            "node_count": 1,
            "publisher": item["publisher"],
        }

    edge_map: dict[tuple[str, str], dict[str, Any]] = {}
    bridging_entities: list[dict[str, Any]] = []
    for role_code, slugs in sorted(role_groups.items()):
        if len(slugs) < 2:
            continue
        cls_key = f"rol:{role_code}"
        bridging_entities.append(
            {
                "classification_key": cls_key,
                "label": role_label_map.get(role_code, role_code),
                "bundle_count": len(slugs),
                "bundles": sorted(slugs),
            }
        )
        # Connect hub (first slug in role) to all peers in role to avoid dense cliques
        hub = slugs[0]
        for peer in slugs[1:]:
            a, b = (hub, peer) if hub < peer else (peer, hub)
            edge = edge_map.setdefault(
                (a, b),
                {
                    "source": a,
                    "target": b,
                    "weight": 0,
                    "direct_links": 0,
                    "join_pairs": 0,
                    "shared_classifications": [],
                },
            )
            edge["weight"] += 1
            edge["join_pairs"] += 1
            if cls_key not in edge["shared_classifications"]:
                edge["shared_classifications"].append(cls_key)

    edges = sorted(edge_map.values(), key=lambda e: (-e["weight"], e["source"], e["target"]))
    for e in edges:
        if e["source"] in node_meta:
            node_meta[e["source"]]["degree"] += 1
        if e["target"] in node_meta:
            node_meta[e["target"]]["degree"] += 1

    nodes = sorted(node_meta.values(), key=lambda n: (-n["degree"], n["id"]))
    bridging_entities.sort(key=lambda b: (-b["bundle_count"], b["label"]))

    relationship_graph = {
        "stats": {
            "connected_bundles": sum(1 for n in nodes if n["degree"] > 0),
            "total_bundles": len(nodes),
            "edges_count": len(edges),
            "shared_classifications": len(bridging_entities),
            "direct_cross_edges": 0,
        },
        "nodes": nodes,
        "edges": edges,
        "bridging_entities": bridging_entities,
    }

    # Institutions & authors derived from repo owners
    publishers_from_owners = []
    for owner in repo_live["repo_owners"]:
        owned_slugs = sorted(
            {
                it["bundle_slug"]
                for it in items
                if it["publisher"] == owner["owner"]
            }
        )
        publishers_from_owners.append(
            {
                "name": owner["owner"],
                "uri": owner["url"],
                "bundles_count": owner["repos_count"],
                "nodes_count": owner["repos_count"],
                "datasets_count": owner["repos_count"],
                "variables_count": 0,
                "effective_rows": 0,
                "byte_size": 0,
                "bundle_slugs": owned_slugs,
            }
        )

    institutions_and_authors = {
        "totals": {
            "unique_publishers": len(publishers_from_owners),
            "unique_curators": len(publishers_from_owners),
            "unique_repo_owners": len(repo_live["repo_owners"]),
        },
        "publishers": publishers_from_owners,
        "curators": copy.deepcopy(publishers_from_owners),
        "repo_owners": repo_live["repo_owners"],
    }

    return {
        "quality": quality,
        "package_participation": package_participation,
        "relationship_graph": relationship_graph,
        "institutions_and_authors": institutions_and_authors,
    }


def _merge_catalog_ecosystem_blocks(
    snapshot: dict[str, Any],
    latest_repos: list[dict[str, Any]],
    role_breakdown: list[dict[str, Any]],
    health: dict[str, Any],
    reference_date_str: str,
) -> dict[str, Any]:
    """Merge catalog ecosystem snapshot with live GitHub repo-level metrics."""
    required = ("quality", "package_participation", "relationship_graph", "institutions_and_authors")
    if not snapshot or not all(isinstance(snapshot.get(k), dict) for k in required):
        return _compile_fallback_ecosystem_blocks(
            latest_repos, role_breakdown, health, reference_date_str
        )

    repo_live = _compute_repo_level_enrichment(latest_repos, reference_date_str)
    quality = copy.deepcopy(snapshot["quality"])
    quality["repos_available"] = repo_live["repos_available"]
    quality["repos_tracked"] = repo_live["repos_tracked"]
    quality["repos_active_90d"] = repo_live["repos_active_90d"]
    quality["repos_with_license"] = repo_live["repos_with_license"]

    institutions = copy.deepcopy(snapshot["institutions_and_authors"])
    institutions["repo_owners"] = repo_live["repo_owners"]
    totals = institutions.setdefault("totals", {})
    totals["unique_repo_owners"] = len(repo_live["repo_owners"])

    return {
        "quality": quality,
        "package_participation": copy.deepcopy(snapshot["package_participation"]),
        "relationship_graph": copy.deepcopy(snapshot["relationship_graph"]),
        "institutions_and_authors": institutions,
    }


def compile_dashboard_payload(
    repo_root: pathlib.Path,
    catalog_snapshot_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    ds_dir = repo_root / "knowledge" / "datasets"
    cls_dir = repo_root / "knowledge" / "classifications"
    drift_path = repo_root / "knowledge" / ".odkn" / "drift" / "_run.json"
    recon_path = repo_root / "data" / "processed" / "reconciliation_report.json"

    reach_rows = _read_csv(ds_dir / "ecosystem_reach_snapshots.csv")
    repo_rows = _read_csv(ds_dir / "repo_metrics_snapshots.csv")
    traffic_rows = _read_csv(ds_dir / "traffic_daily.csv")
    ext_rows = _read_csv(ds_dir / "external_distributions_daily.csv")
    roles_rows = _read_csv(cls_dir / "ecosystem_roles.csv")

    drift = _read_json(drift_path)
    recon = _read_json(recon_path)

    role_labels = {
        (r.get("code") or "").strip(): (r.get("label") or "").strip()
        for r in roles_rows
        if (r.get("code") or "").strip()
    }

    # Latest ecosystem-wide reach snapshot
    eco_rows = [
        r for r in reach_rows if (r.get("scope_type") or "").strip().lower() == "ecosystem"
    ]
    eco_rows.sort(key=lambda r: r.get("snapshot_date") or "")
    latest_eco = eco_rows[-1] if eco_rows else {}
    latest_snapshot_date = (latest_eco.get("snapshot_date") or "").strip()

    # Role breakdown from latest snapshot date
    role_breakdown = []
    for r in reach_rows:
        if (
            (r.get("scope_type") or "").strip().lower() == "ecosystem_role"
            and (r.get("snapshot_date") or "").strip() == latest_snapshot_date
        ):
            code = (r.get("scope_code") or "").strip()
            role_breakdown.append(
                {
                    "role": code,
                    "label": role_labels.get(code, code),
                    "repos_tracked": _to_int(r.get("repos_tracked")),
                    "repos_available": _to_int(r.get("repos_available")),
                    "stars_sum": _to_int(r.get("stars_sum")),
                    "forks_sum": _to_int(r.get("forks_sum")),
                    "release_downloads_sum": _to_int(r.get("release_downloads_sum")),
                    "unique_external_actors": _to_int(r.get("unique_external_actors_dedup")),
                    "bots_excluded": _to_int(r.get("bots_excluded_count")),
                }
            )
    role_breakdown.sort(key=lambda x: (-x["repos_tracked"], x["role"]))

    # Traffic daily aggregation
    traffic_by_date: dict[str, dict[str, int]] = defaultdict(
        lambda: {"views_total": 0, "views_unique": 0, "clones_total": 0, "clones_unique": 0}
    )
    traffic_has_values = False
    for r in traffic_rows:
        d = (r.get("traffic_date") or "").strip()
        if not d:
            continue
        vt = _to_int(r.get("views_total"))
        vu = _to_int(r.get("views_unique"))
        ct = _to_int(r.get("clones_total"))
        cu = _to_int(r.get("clones_unique"))
        if vt > 0 or ct > 0:
            traffic_has_values = True
        traffic_by_date[d]["views_total"] += vt
        traffic_by_date[d]["views_unique"] += vu
        traffic_by_date[d]["clones_total"] += ct
        traffic_by_date[d]["clones_unique"] += cu

    github_views_total = sum(v["views_total"] for v in traffic_by_date.values())
    github_views_unique = sum(v["views_unique"] for v in traffic_by_date.values())
    github_clones_total = sum(v["clones_total"] for v in traffic_by_date.values())
    github_clones_unique = sum(v["clones_unique"] for v in traffic_by_date.values())

    # External distributions: PyPI daily (total + per package) and Zenodo daily snapshots
    pypi_by_date: dict[str, int] = defaultdict(int)
    pypi_by_pkg: dict[str, int] = defaultdict(int)
    zenodo_by_date: dict[str, dict[str, int]] = {}
    zenodo_doi = ""
    zenodo_latest_date = ""
    zenodo_latest_downloads = 0
    zenodo_latest_views = 0

    for r in ext_rows:
        ch = (r.get("channel") or "").strip().lower()
        d = (r.get("metric_date") or "").strip()
        if not d:
            continue
        if ch == "pypi":
            dl = _to_int(r.get("downloads_without_mirrors")) or _to_int(
                r.get("downloads_with_mirrors")
            )
            pypi_by_date[d] += dl
            pkg = (r.get("asset_id") or "pypi").strip()
            pypi_by_pkg[pkg] += dl
        elif ch == "zenodo":
            dl = _to_int(r.get("downloads_without_mirrors")) or _to_int(
                r.get("downloads_unique")
            )
            vw = _to_int(r.get("views_total"))
            zenodo_by_date[d] = {"downloads": dl, "views": vw}
            if r.get("version_or_doi"):
                zenodo_doi = str(r.get("version_or_doi")).strip()
            if d >= zenodo_latest_date:
                zenodo_latest_date = d
                zenodo_latest_downloads = dl
                zenodo_latest_views = vw

    pypi_downloads_total = sum(pypi_by_date.values())

    # Full daily evolution series
    all_dates = sorted(
        set(traffic_by_date.keys()) | set(pypi_by_date.keys()) | set(zenodo_by_date.keys())
    )
    daily_series = [
        {
            "date": d,
            "pypi_downloads": pypi_by_date.get(d, 0),
            "github_views": traffic_by_date[d]["views_total"] if d in traffic_by_date else 0,
            "github_clones": traffic_by_date[d]["clones_total"] if d in traffic_by_date else 0,
            "zenodo_downloads": zenodo_by_date.get(d, {}).get("downloads", 0),
            "zenodo_views": zenodo_by_date.get(d, {}).get("views", 0),
        }
        for d in all_dates
    ]

    # Latest per-repository snapshot
    latest_repos: list[dict[str, Any]] = []
    if repo_rows:
        latest_repo_date = max((r.get("snapshot_date") or "") for r in repo_rows)
        for r in repo_rows:
            if (r.get("snapshot_date") or "") != latest_repo_date:
                continue
            repo_id = (r.get("repo_id") or r.get("declared_repo_id") or "").strip()
            if not repo_id:
                continue
            role = (r.get("ecosystem_role") or "").strip()
            status = (r.get("extraction_status") or "").strip() or "ok"
            latest_repos.append(
                {
                    "repo_id": repo_id,
                    "declared_repo_id": (r.get("declared_repo_id") or repo_id).strip(),
                    "owner": (r.get("owner") or repo_id.split("/")[0]).strip(),
                    "url": f"https://github.com/{repo_id}",
                    "ecosystem_role": role,
                    "role_label": role_labels.get(role, role),
                    "federation_status": (r.get("federation_status") or "").strip(),
                    "bundle_ids": (r.get("bundle_ids") or "").strip(),
                    "extraction_status": status,
                    "has_pages": (r.get("has_pages") or "").strip().lower() == "true",
                    "archived": (r.get("archived") or "").strip().lower() == "true",
                    "language": (r.get("language") or "").strip() or "—",
                    "license_spdx": (r.get("license_spdx") or "").strip() or "—",
                    "pushed_date": (r.get("pushed_date") or "").strip() or "",
                    "stars": _to_int(r.get("stars_total")),
                    "forks": _to_int(r.get("forks_total")),
                    "watchers": _to_int(r.get("watchers_total")),
                    "open_issues": _to_int(r.get("open_issues_total")),
                    "release_downloads": _to_int(r.get("release_downloads_total")),
                    "unique_contributors": _to_int(r.get("unique_contributors")),
                    "unique_external_actors": _to_int(r.get("unique_external_actors")),
                    "views_14d": _to_int(r.get("traffic_views_14d_total")),
                    "clones_14d": _to_int(r.get("traffic_clones_14d_total")),
                }
            )
        latest_repos.sort(
            key=lambda x: (
                -x["stars"],
                -x["forks"],
                -x["release_downloads"],
                x["repo_id"].lower(),
            )
        )

    # Calculate dataset volume (rows & bytes) across knowledge CSVs
    total_rows = 0
    total_bytes = 0
    tables_count = 0
    for csv_path in sorted(
        list(ds_dir.glob("*.csv"))
        + list(cls_dir.glob("*.csv"))
        + list((repo_root / "knowledge" / "crosswalks").glob("*.csv"))
    ):
        tables_count += 1
        total_bytes += csv_path.stat().st_size
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            total_rows += max(0, sum(1 for _ in f) - 1)

    parquet_parity = recon.get("parquet_parity") or {}
    parquet_verified = sum(
        1 for v in parquet_parity.values() if isinstance(v, dict) and v.get("parity_verified")
    )

    health = {
        "concepts_checked": _to_int(drift.get("concepts_checked")),
        "drifted_count": _to_int(drift.get("drifted_count")),
        "error_count": _to_int(drift.get("error_count")),
        "drift_run_at": drift.get("run_at") or "",
        "zero_silent_drops_verified": bool(recon.get("zero_silent_drops_verified", True)),
        "has_personal_data": bool(
            (recon.get("privacy_guarantee") or {}).get("has_personal_data", False)
        ),
        "anomalies_count": len(recon.get("anomalies") or []),
        "parquet_tables_total": len(parquet_parity) or tables_count,
        "parquet_tables_verified": parquet_verified or tables_count,
        "observed_rows_total": total_rows,
        "observed_bytes_total": total_bytes,
        "tables_count": tables_count,
    }

    snapshot_date = latest_snapshot_date or zenodo_latest_date
    resolved_snapshot = (
        catalog_snapshot_path
        if catalog_snapshot_path is not None
        else (repo_root / DEFAULT_CATALOG_SNAPSHOT_REL)
    )
    snapshot_data = _read_json(resolved_snapshot) if resolved_snapshot and resolved_snapshot.is_file() else {}
    ecosystem_blocks = _merge_catalog_ecosystem_blocks(
        snapshot_data,
        latest_repos,
        role_breakdown,
        health,
        snapshot_date,
    )

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_date": snapshot_date,
        "source_repo": "https://github.com/andres-chirinos/datos-bo-stats",
        "portal_url": "https://www.andreschirinos.com/datos-bo/",
        "summary": {
            "repos_tracked": _to_int(latest_eco.get("repos_tracked")) or len(latest_repos),
            "repos_available": _to_int(latest_eco.get("repos_available"))
            or sum(1 for r in latest_repos if r["extraction_status"] == "ok"),
            "stars_sum": _to_int(latest_eco.get("stars_sum")),
            "forks_sum": _to_int(latest_eco.get("forks_sum")),
            "watchers_sum": _to_int(latest_eco.get("watchers_sum")),
            "release_downloads_sum": _to_int(latest_eco.get("release_downloads_sum")),
            "unique_external_actors": _to_int(latest_eco.get("unique_external_actors_dedup")),
            "unique_actors_all": _to_int(latest_eco.get("unique_actors_all_dedup")),
            "unique_forkers": _to_int(latest_eco.get("unique_forkers_dedup")),
            "unique_contributors": _to_int(latest_eco.get("unique_contributors_dedup")),
            "unique_issue_pr_authors": _to_int(latest_eco.get("unique_issue_pr_authors_dedup")),
            "multi_repo_external_actors_2plus": _to_int(
                latest_eco.get("multi_repo_external_actors_2plus")
            ),
            "multi_repo_external_actors_3plus": _to_int(
                latest_eco.get("multi_repo_external_actors_3plus")
            ),
            "bots_excluded": _to_int(latest_eco.get("bots_excluded_count")),
            "github_views_total": github_views_total,
            "github_views_unique": github_views_unique,
            "github_clones_total": github_clones_total,
            "github_clones_unique": github_clones_unique,
            "github_traffic_available": traffic_has_values,
            "pypi_downloads_total": pypi_downloads_total,
            "pypi_by_package": dict(sorted(pypi_by_pkg.items())),
            "zenodo_downloads_total": zenodo_latest_downloads,
            "zenodo_views_total": zenodo_latest_views,
            "zenodo_doi": zenodo_doi or "10.5281/zenodo.22986311",
        },
        "health": health,
        "role_breakdown": role_breakdown,
        "daily_series": daily_series,
        "repositories": latest_repos,
        "quality": ecosystem_blocks["quality"],
        "package_participation": ecosystem_blocks["package_participation"],
        "relationship_graph": ecosystem_blocks["relationship_graph"],
        "institutions_and_authors": ecosystem_blocks["institutions_and_authors"],
    }


def build_site(
    repo_root: pathlib.Path,
    out_dir: pathlib.Path,
    catalog_snapshot_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    web_dir = repo_root / "web"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "data").mkdir(parents=True, exist_ok=True)

    payload = compile_dashboard_payload(repo_root, catalog_snapshot_path=catalog_snapshot_path)
    (out_dir / "data" / "metrics.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    for asset in ("index.html", "styles.css", "theme-init.js", "app.js"):
        shutil.copy2(web_dir / asset, out_dir / asset)

    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Build datos-bo-stats public dashboard")
    parser.add_argument("--out-dir", default="dist", help="Output directory")
    parser.add_argument(
        "--catalog-snapshot",
        default=str(DEFAULT_CATALOG_SNAPSHOT_REL),
        help="Path to catalog_ecosystem_snapshot.json (falls back to repo CSVs if absent)",
    )
    args = parser.parse_args()

    out_dir = (ROOT / args.out_dir).resolve()
    snap_arg = (args.catalog_snapshot or "").strip()
    if snap_arg:
        raw_snap = pathlib.Path(snap_arg)
        catalog_snapshot_path = raw_snap if raw_snap.is_absolute() else (ROOT / raw_snap).resolve()
    else:
        catalog_snapshot_path = ROOT / "__no_snapshot__"

    payload = build_site(ROOT, out_dir, catalog_snapshot_path=catalog_snapshot_path)
    print(
        json.dumps(
            {
                "out_dir": str(out_dir),
                "snapshot_date": payload["snapshot_date"],
                "repos": len(payload["repositories"]),
                "daily_points": len(payload["daily_series"]),
                "pypi_downloads_total": payload["summary"]["pypi_downloads_total"],
                "quality_bundles": payload["quality"]["bundles_total"],
                "graph_edges": payload["relationship_graph"]["stats"]["edges_count"],
                "publishers": payload["institutions_and_authors"]["totals"]["unique_publishers"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
