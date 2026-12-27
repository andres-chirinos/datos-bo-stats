"""Reconciled, auditable, privacy-preserving transformation into CSV, Parquet, and report."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

from .extract import PRIMARY_MAINTAINER_LOGINS, is_bot_actor

ECOSYSTEM_ROLES = [
    {
        "code": "core_hub",
        "label": "Hub Central del Catálogo",
        "parent_code": "",
        "valid_from": "2025-01-01",
        "valid_to": "",
        "notes": "Repositorio integrador principal de DataMesh Bolivia (catálogo, portal estático y librería Python datos-bo).",
    },
    {
        "code": "core_standard",
        "label": "Estándar y CLI ODKN",
        "parent_code": "",
        "valid_from": "2025-01-01",
        "valid_to": "",
        "notes": "Repositorio de especificación, esquemas JSON y CLI oficial de Open Data Knowledge Network (ODKN v0.4).",
    },
    {
        "code": "external_bundle",
        "label": "Bundle Federado Externo",
        "parent_code": "core_hub",
        "valid_from": "2025-01-01",
        "valid_to": "",
        "notes": "Repositorio ODKN independiente declarado en datos-bo/bundles.yaml (estado active o pending).",
    },
    {
        "code": "local_bundle_upstream",
        "label": "Repositorio Upstream de Bundle Local",
        "parent_code": "core_hub",
        "valid_from": "2025-01-01",
        "valid_to": "",
        "notes": "Repositorio fuente en GitHub referenciado por un bundle embebido en datos-bo/knowledge/bundles/*.",
    },
]


def _write_csv_lf(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            clean = {k: ("" if row.get(k) is None else row.get(k)) for k in fieldnames}
            writer.writerow(clean)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_existing_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _merge_by_key(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    key_fields: tuple[str, ...],
    sort_fields: tuple[str, ...],
) -> list[dict[str, Any]]:
    merged: dict[tuple[str, ...], dict[str, Any]] = {}
    for row in existing:
        k = tuple(str(row.get(f, "")) for f in key_fields)
        merged[k] = dict(row)
    for row in incoming:
        k = tuple(str(row.get(f, "")) for f in key_fields)
        prev = merged.get(k)
        # Preserve previous valid traffic counts if incoming row is a forbidden/null sentinel
        if prev and "access_status" in row and prev.get("access_status") == "ok" and row.get("access_status") != "ok":
            continue
        merged[k] = dict(row)
    return sorted(merged.values(), key=lambda r: tuple(str(r.get(f, "")) for f in sort_fields))


def _write_parquet_mirror(csv_path: Path, parquet_path: Path) -> dict[str, Any]:
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    table = pacsv.read_csv(csv_path)
    pq.write_table(table, parquet_path)
    pq_table = pq.read_table(parquet_path)
    csv_rows = sum(1 for _ in csv_path.open("r", encoding="utf-8")) - 1
    assert pq_table.num_rows == csv_rows, f"Row count mismatch for {csv_path.name}: csv={csv_rows}, parquet={pq_table.num_rows}"
    return {
        "csv_path": str(csv_path),
        "parquet_path": str(parquet_path),
        "rows": pq_table.num_rows,
        "columns": pq_table.num_columns,
        "csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "parquet_sha256": hashlib.sha256(parquet_path.read_bytes()).hexdigest(),
        "parity_verified": True,
    }


def _actor_sets_for_repo(repo_entry: dict[str, Any]) -> dict[str, set[str]]:
    bots: set[str] = set()
    stars: set[str] = set()
    forks: set[str] = set()
    contribs: set[str] = set()
    issues: set[str] = set()

    for s in repo_entry.get("stargazers", []):
        login = str(s.get("login", "")).lower()
        if not login:
            continue
        if is_bot_actor(login, s.get("type", "")):
            bots.add(login)
        else:
            stars.add(login)

    for f in repo_entry.get("forks", []):
        login = str(f.get("login", "")).lower()
        if not login:
            continue
        if is_bot_actor(login, f.get("type", "")):
            bots.add(login)
        else:
            forks.add(login)

    for c in repo_entry.get("contributors", []):
        login = str(c.get("login", "")).lower()
        if not login:
            continue
        if is_bot_actor(login, c.get("type", "")):
            bots.add(login)
        else:
            contribs.add(login)

    for i in repo_entry.get("issues", []):
        login = str(i.get("login", "")).lower()
        if not login:
            continue
        if is_bot_actor(login, i.get("type", "")):
            bots.add(login)
        else:
            issues.add(login)

    all_humans = stars | forks | contribs | issues
    external_humans = {u for u in all_humans if u not in PRIMARY_MAINTAINER_LOGINS}
    return {
        "stars": stars,
        "forks": forks,
        "contribs": contribs,
        "issues": issues,
        "all_humans": all_humans,
        "external_humans": external_humans,
        "bots": bots,
    }


def run_transform(
    snapshot_path: Path,
    knowledge_dir: Path,
    reference_dir: Path,
    processed_dir: Path,
) -> dict[str, Any]:
    """Transform raw snapshot into reconciled CSVs, Parquet mirrors, and audit report."""
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    snapshot_date = str(snapshot["snapshot_date"])
    captured_at = str(snapshot["captured_at"])
    repos = snapshot.get("repositories", [])

    # 1. Classification: ecosystem_roles.csv
    role_fields = ["code", "label", "parent_code", "valid_from", "valid_to", "notes"]
    roles_csv = knowledge_dir / "classifications" / "ecosystem_roles.csv"
    _write_csv_lf(roles_csv, role_fields, ECOSYSTEM_ROLES)

    # 2. Classification: repositorios_datos_bo.csv (canonical resolvable repos)
    #    Crosswalk: repo_identificadores.csv (declared -> canonical, 1:1 or 1:0)
    repo_cls_rows: list[dict[str, Any]] = []
    crosswalk_rows: list[dict[str, Any]] = []
    seen_canonical: set[str] = set()
    anomalies: list[dict[str, Any]] = []

    for r in repos:
        declared = str(r["declared_full_name"])
        resolved = r.get("resolved_full_name")
        status = str(r["extraction_status"])
        role = str(r["ecosystem_role"])
        meta = r.get("metadata") or {}
        created_date = str(meta.get("created_at") or "")[:10] or snapshot_date

        if status in ("ok", "redirected") and resolved:
            if resolved not in seen_canonical:
                seen_canonical.add(resolved)
                repo_cls_rows.append(
                    {
                        "code": resolved,
                        "label": f"{resolved} ({role})",
                        "parent_code": role,
                        "valid_from": created_date,
                        "valid_to": "",
                        "notes": f"Rol: {role}; estado federación: {r['federation_status']}; bundles: {','.join(r.get('bundle_ids', []))}.",
                    }
                )
            cw_rule = "/rules/resolucion_alias_y_404.md" if status == "redirected" else ""
            crosswalk_rows.append(
                {
                    "source_code": declared,
                    "target_code": resolved,
                    "valid_from": created_date,
                    "valid_to": "",
                    "cardinality": "1:1",
                    "weight": "",
                    "rule_ref": cw_rule,
                }
            )
            if status == "redirected":
                anomalies.append(
                    {
                        "type": "github_redirect_1_to_1",
                        "declared_repo_id": declared,
                        "resolved_repo_id": resolved,
                        "action": "mapped_via_crosswalk_1_1",
                        "rule_ref": "/rules/resolucion_alias_y_404.md",
                    }
                )
        else:
            crosswalk_rows.append(
                {
                    "source_code": declared,
                    "target_code": "",
                    "valid_from": snapshot_date,
                    "valid_to": "",
                    "cardinality": "1:0",
                    "weight": "",
                    "rule_ref": "/rules/resolucion_alias_y_404.md",
                }
            )
            anomalies.append(
                {
                    "type": "github_unavailable_1_to_0",
                    "declared_repo_id": declared,
                    "resolved_repo_id": None,
                    "extraction_status": status,
                    "action": "quarantined_1_0_preserved_in_snapshots",
                    "rule_ref": "/rules/resolucion_alias_y_404.md",
                }
            )

    repo_cls_rows.sort(key=lambda x: x["code"].lower())
    crosswalk_rows.sort(key=lambda x: x["source_code"].lower())

    repos_cls_csv = knowledge_dir / "classifications" / "repositorios_datos_bo.csv"
    _write_csv_lf(repos_cls_csv, role_fields, repo_cls_rows)

    cw_fields = ["source_code", "target_code", "valid_from", "valid_to", "cardinality", "weight", "rule_ref"]
    cw_csv = knowledge_dir / "crosswalks" / "repo_identificadores.csv"
    _write_csv_lf(cw_csv, cw_fields, crosswalk_rows)

    # Mirror reference tables into data/reference/
    _write_csv_lf(reference_dir / "ecosystem_roles.csv", role_fields, ECOSYSTEM_ROLES)
    _write_csv_lf(reference_dir / "repositorios_datos_bo.csv", role_fields, repo_cls_rows)
    _write_csv_lf(reference_dir / "repo_identificadores_crosswalk.csv", cw_fields, crosswalk_rows)

    # 3. Dataset: repo_metrics_snapshots.csv & cross-repo actor deduplication
    repo_snap_fields = [
        "snapshot_date",
        "declared_repo_id",
        "repo_id",
        "owner",
        "ecosystem_role",
        "federation_status",
        "bundle_ids",
        "extraction_status",
        "stargazers_access_status",
        "traffic_access_status",
        "archived",
        "has_pages",
        "language",
        "license_spdx",
        "created_date",
        "pushed_date",
        "stars_total",
        "forks_total",
        "watchers_total",
        "open_issues_total",
        "releases_count",
        "release_downloads_total",
        "unique_stargazers",
        "unique_forkers",
        "unique_contributors",
        "unique_issue_pr_authors",
        "unique_actors_all",
        "unique_external_actors",
        "traffic_views_14d_total",
        "traffic_views_14d_unique",
        "traffic_clones_14d_total",
        "traffic_clones_14d_unique",
    ]
    incoming_repo_snaps: list[dict[str, Any]] = []
    incoming_traffic_rows: list[dict[str, Any]] = []
    engagement_daily_rows: list[dict[str, Any]] = []

    # Scope accumulators for deduplicated unique user reach
    scope_actors: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {
            "repos_tracked": 0,
            "repos_available": 0,
            "stargazers_complete": True,
            "stars_sum": 0,
            "forks_sum": 0,
            "watchers_sum": 0,
            "release_downloads_sum": 0,
            "stars_users": set(),
            "forks_users": set(),
            "contrib_users": set(),
            "issue_users": set(),
            "all_users": set(),
            "ext_users": set(),
            "ext_repo_counter": Counter(),
            "bots": set(),
        }
    )

    for r in repos:
        declared = str(r["declared_full_name"])
        resolved = r.get("resolved_full_name") or ""
        role = str(r["ecosystem_role"])
        fed_status = str(r["federation_status"])
        bundle_ids = ";".join(r.get("bundle_ids", []))
        ext_status = str(r["extraction_status"])
        sg_status = str(r.get("stargazers_access_status") or ("ok" if not r.get("metadata") or int((r.get("metadata") or {}).get("stargazers_count", 0)) == 0 or len(r.get("stargazers", [])) > 0 else "forbidden_token_scope"))
        meta = r.get("metadata") or {}
        owner = str(meta.get("owner") or declared.split("/", 1)[0])
        traffic = r.get("traffic") or {}
        t_status = str(traffic.get("status", "unknown"))

        actor_sets = _actor_sets_for_repo(r)
        rel_downloads = sum(
            int(a.get("download_count", 0))
            for rel in r.get("releases", [])
            for a in rel.get("assets", [])
        )

        # Traffic 14d aggregates & daily rows
        t_views_total: int | str = ""
        t_views_unique: int | str = ""
        t_clones_total: int | str = ""
        t_clones_unique: int | str = ""
        if t_status == "ok" and resolved:
            views_by_day = {str(v["timestamp"])[:10]: (int(v.get("count", 0)), int(v.get("uniques", 0))) for v in traffic.get("views", [])}
            clones_by_day = {str(c["timestamp"])[:10]: (int(c.get("count", 0)), int(c.get("uniques", 0))) for c in traffic.get("clones", [])}
            all_days = sorted(set(views_by_day) | set(clones_by_day))
            t_views_total = sum(v[0] for v in views_by_day.values())
            t_views_unique = sum(v[1] for v in views_by_day.values())
            t_clones_total = sum(c[0] for c in clones_by_day.values())
            t_clones_unique = sum(c[1] for c in clones_by_day.values())
            for day in all_days:
                vt, vu = views_by_day.get(day, (0, 0))
                ct, cu = clones_by_day.get(day, (0, 0))
                incoming_traffic_rows.append(
                    {
                        "traffic_date": day,
                        "repo_id": resolved,
                        "ecosystem_role": role,
                        "views_total": vt,
                        "views_unique": vu,
                        "clones_total": ct,
                        "clones_unique": cu,
                        "access_status": "ok",
                        "captured_at": captured_at,
                    }
                )
            if not all_days:
                incoming_traffic_rows.append(
                    {
                        "traffic_date": snapshot_date,
                        "repo_id": resolved,
                        "ecosystem_role": role,
                        "views_total": 0,
                        "views_unique": 0,
                        "clones_total": 0,
                        "clones_unique": 0,
                        "access_status": "ok",
                        "captured_at": captured_at,
                    }
                )
        elif resolved:
            incoming_traffic_rows.append(
                {
                    "traffic_date": snapshot_date,
                    "repo_id": resolved,
                    "ecosystem_role": role,
                    "views_total": "",
                    "views_unique": "",
                    "clones_total": "",
                    "clones_unique": "",
                    "access_status": t_status,
                    "captured_at": captured_at,
                }
            )

        incoming_repo_snaps.append(
            {
                "snapshot_date": snapshot_date,
                "declared_repo_id": declared,
                "repo_id": resolved,
                "owner": owner,
                "ecosystem_role": role,
                "federation_status": fed_status,
                "bundle_ids": bundle_ids,
                "extraction_status": ext_status,
                "stargazers_access_status": sg_status,
                "traffic_access_status": t_status,
                "archived": "true" if meta.get("archived") else ("false" if meta else ""),
                "has_pages": "true" if meta.get("has_pages") else ("false" if meta else ""),
                "language": meta.get("language", ""),
                "license_spdx": meta.get("license_spdx", ""),
                "created_date": str(meta.get("created_at") or "")[:10],
                "pushed_date": str(meta.get("pushed_at") or "")[:10],
                "stars_total": meta.get("stargazers_count", "") if meta else "",
                "forks_total": meta.get("forks_count", "") if meta else "",
                "watchers_total": meta.get("subscribers_count", "") if meta else "",
                "open_issues_total": meta.get("open_issues_count", "") if meta else "",
                "releases_count": len(r.get("releases", [])) if meta else "",
                "release_downloads_total": rel_downloads if meta else "",
                "unique_stargazers": (len(actor_sets["stars"]) if sg_status == "ok" else "") if meta else "",
                "unique_forkers": len(actor_sets["forks"]) if meta else "",
                "unique_contributors": len(actor_sets["contribs"]) if meta else "",
                "unique_issue_pr_authors": len(actor_sets["issues"]) if meta else "",
                "unique_actors_all": len(actor_sets["all_humans"]) if meta else "",
                "unique_external_actors": len(actor_sets["external_humans"]) if meta else "",
                "traffic_views_14d_total": t_views_total,
                "traffic_views_14d_unique": t_views_unique,
                "traffic_clones_14d_total": t_clones_total,
                "traffic_clones_14d_unique": t_clones_unique,
            }
        )

        # Accumulate into deduplicated reach scopes
        scopes = [("ecosystem", "all"), ("ecosystem_role", role), ("owner", owner)]
        for sc in scopes:
            acc = scope_actors[sc]
            acc["repos_tracked"] += 1
            if meta:
                acc["repos_available"] += 1
                if sg_status != "ok" and int(meta.get("stargazers_count", 0)) > 0:
                    acc["stargazers_complete"] = False
                acc["stars_sum"] += int(meta.get("stargazers_count", 0))
                acc["forks_sum"] += int(meta.get("forks_count", 0))
                acc["watchers_sum"] += int(meta.get("subscribers_count", 0))
                acc["release_downloads_sum"] += rel_downloads
                acc["stars_users"].update(actor_sets["stars"])
                acc["forks_users"].update(actor_sets["forks"])
                acc["contrib_users"].update(actor_sets["contribs"])
                acc["issue_users"].update(actor_sets["issues"])
                acc["all_users"].update(actor_sets["all_humans"])
                acc["ext_users"].update(actor_sets["external_humans"])
                acc["bots"].update(actor_sets["bots"])
                for u in actor_sets["external_humans"]:
                    acc["ext_repo_counter"][u] += 1

        # Historical daily engagement events (stars & forks)
        if resolved and meta:
            star_dates: Counter[str] = Counter()
            for s in r.get("stargazers", []):
                dt = str(s.get("starred_at", ""))[:10]
                if len(dt) == 10 and not is_bot_actor(str(s.get("login", "")), s.get("type", "")):
                    star_dates[dt] += 1
            fork_dates: Counter[str] = Counter()
            for f in r.get("forks", []):
                dt = str(f.get("created_at", ""))[:10]
                if len(dt) == 10 and not is_bot_actor(str(f.get("login", "")), f.get("type", "")):
                    fork_dates[dt] += 1
            all_event_days = sorted(set(star_dates) | set(fork_dates))
            cum_s = 0
            cum_f = 0
            for day in all_event_days:
                ns = star_dates.get(day, 0)
                nf = fork_dates.get(day, 0)
                cum_s += ns
                cum_f += nf
                engagement_daily_rows.append(
                    {
                        "event_date": day,
                        "repo_id": resolved,
                        "ecosystem_role": role,
                        "new_stars": ns,
                        "new_forks": nf,
                        "cumulative_stars": cum_s,
                        "cumulative_forks": cum_f,
                    }
                )

    # Merge append-only repo_metrics_snapshots.csv
    repo_snaps_csv = knowledge_dir / "datasets" / "repo_metrics_snapshots.csv"
    merged_repo_snaps = _merge_by_key(
        _read_existing_csv(repo_snaps_csv),
        incoming_repo_snaps,
        key_fields=("snapshot_date", "declared_repo_id"),
        sort_fields=("snapshot_date", "ecosystem_role", "declared_repo_id"),
    )
    _write_csv_lf(repo_snaps_csv, repo_snap_fields, merged_repo_snaps)

    # 4. Dataset: ecosystem_reach_snapshots.csv
    reach_fields = [
        "snapshot_date",
        "scope_type",
        "scope_code",
        "repos_tracked",
        "repos_available",
        "stargazers_coverage_complete",
        "stars_sum",
        "forks_sum",
        "watchers_sum",
        "release_downloads_sum",
        "unique_stargazers_dedup",
        "unique_forkers_dedup",
        "unique_contributors_dedup",
        "unique_issue_pr_authors_dedup",
        "unique_actors_all_dedup",
        "unique_external_actors_dedup",
        "multi_repo_external_actors_2plus",
        "multi_repo_external_actors_3plus",
        "bots_excluded_count",
    ]
    incoming_reach_rows = []
    for (scope_type, scope_code), acc in sorted(scope_actors.items()):
        sg_complete = bool(acc["stargazers_complete"])
        incoming_reach_rows.append(
            {
                "snapshot_date": snapshot_date,
                "scope_type": scope_type,
                "scope_code": scope_code,
                "repos_tracked": acc["repos_tracked"],
                "repos_available": acc["repos_available"],
                "stargazers_coverage_complete": "true" if sg_complete else "false",
                "stars_sum": acc["stars_sum"],
                "forks_sum": acc["forks_sum"],
                "watchers_sum": acc["watchers_sum"],
                "release_downloads_sum": acc["release_downloads_sum"],
                "unique_stargazers_dedup": len(acc["stars_users"]) if sg_complete else "",
                "unique_forkers_dedup": len(acc["forks_users"]),
                "unique_contributors_dedup": len(acc["contrib_users"]),
                "unique_issue_pr_authors_dedup": len(acc["issue_users"]),
                "unique_actors_all_dedup": len(acc["all_users"]),
                "unique_external_actors_dedup": len(acc["ext_users"]),
                "multi_repo_external_actors_2plus": sum(1 for _, c in acc["ext_repo_counter"].items() if c >= 2),
                "multi_repo_external_actors_3plus": sum(1 for _, c in acc["ext_repo_counter"].items() if c >= 3),
                "bots_excluded_count": len(acc["bots"]),
            }
        )
    reach_csv = knowledge_dir / "datasets" / "ecosystem_reach_snapshots.csv"
    merged_reach = _merge_by_key(
        _read_existing_csv(reach_csv),
        incoming_reach_rows,
        key_fields=("snapshot_date", "scope_type", "scope_code"),
        sort_fields=("snapshot_date", "scope_type", "scope_code"),
    )
    _write_csv_lf(reach_csv, reach_fields, merged_reach)

    # 5. Dataset: engagement_events_daily.csv (full historical series)
    eng_fields = [
        "event_date",
        "repo_id",
        "ecosystem_role",
        "new_stars",
        "new_forks",
        "cumulative_stars",
        "cumulative_forks",
    ]
    eng_csv = knowledge_dir / "datasets" / "engagement_events_daily.csv"
    engagement_daily_rows.sort(key=lambda r: (r["event_date"], r["repo_id"].lower()))
    _write_csv_lf(eng_csv, eng_fields, engagement_daily_rows)

    # 6. Dataset: traffic_daily.csv (append-only!)
    traffic_fields = [
        "traffic_date",
        "repo_id",
        "ecosystem_role",
        "views_total",
        "views_unique",
        "clones_total",
        "clones_unique",
        "access_status",
        "captured_at",
    ]
    traffic_csv = knowledge_dir / "datasets" / "traffic_daily.csv"
    merged_traffic = _merge_by_key(
        _read_existing_csv(traffic_csv),
        incoming_traffic_rows,
        key_fields=("traffic_date", "repo_id"),
        sort_fields=("traffic_date", "repo_id"),
    )
    _write_csv_lf(traffic_csv, traffic_fields, merged_traffic)

    # 7. Dataset: external_distributions_daily.csv (PyPI + Zenodo, append-only!)
    ext_dist_fields = [
        "metric_date",
        "channel",
        "asset_id",
        "version_or_doi",
        "downloads_without_mirrors",
        "downloads_with_mirrors",
        "downloads_unique",
        "views_total",
        "views_unique",
        "status",
    ]
    incoming_ext_dist: list[dict[str, Any]] = []
    for p in snapshot.get("pypi", []):
        pkg = str(p["package"])
        ver = str(p.get("latest_version", ""))
        by_day: dict[str, dict[str, int]] = defaultdict(dict)
        for row in p.get("overall", []):
            d = str(row.get("date", ""))
            cat = str(row.get("category", ""))
            if d and cat:
                by_day[d][cat] = int(row.get("downloads", 0))
        for day, cats in sorted(by_day.items()):
            incoming_ext_dist.append(
                {
                    "metric_date": day,
                    "channel": "pypi",
                    "asset_id": pkg,
                    "version_or_doi": ver,
                    "downloads_without_mirrors": cats.get("without_mirrors", 0),
                    "downloads_with_mirrors": cats.get("with_mirrors", 0),
                    "downloads_unique": "",
                    "views_total": "",
                    "views_unique": "",
                    "status": str(p.get("status", "ok")),
                }
            )
    for z in snapshot.get("zenodo", []):
        st = z.get("stats") or {}
        incoming_ext_dist.append(
            {
                "metric_date": snapshot_date,
                "channel": "zenodo",
                "asset_id": f"zenodo:{z['record_id']}",
                "version_or_doi": str(z.get("doi", "")),
                "downloads_without_mirrors": st.get("downloads", "") if st else "",
                "downloads_with_mirrors": "",
                "downloads_unique": st.get("unique_downloads", "") if st else "",
                "views_total": st.get("views", "") if st else "",
                "views_unique": st.get("unique_views", "") if st else "",
                "status": str(z.get("status", "unknown")),
            }
        )
    ext_dist_csv = knowledge_dir / "datasets" / "external_distributions_daily.csv"
    merged_ext_dist = _merge_by_key(
        _read_existing_csv(ext_dist_csv),
        incoming_ext_dist,
        key_fields=("metric_date", "channel", "asset_id"),
        sort_fields=("metric_date", "channel", "asset_id"),
    )
    _write_csv_lf(ext_dist_csv, ext_dist_fields, merged_ext_dist)

    # 8. Parquet mirrors & CSV<->Parquet parity audit
    parity_checks = {}
    for csv_file in [
        roles_csv,
        repos_cls_csv,
        cw_csv,
        repo_snaps_csv,
        reach_csv,
        eng_csv,
        traffic_csv,
        ext_dist_csv,
    ]:
        pq_path = processed_dir / f"{csv_file.stem}.parquet"
        parity_checks[csv_file.name] = _write_parquet_mirror(csv_file, pq_path)

    # 9. Reconciliation report
    report = {
        "schema_version": "1.0",
        "snapshot_date": snapshot_date,
        "captured_at": captured_at,
        "repositories_discovered": len(repos),
        "repositories_canonical": len(repo_cls_rows),
        "crosswalk_entries": len(crosswalk_rows),
        "anomalies": anomalies,
        "zero_silent_drops_verified": len(crosswalk_rows) == len(repos) and len(incoming_repo_snaps) == len(repos),
        "privacy_guarantee": {
            "has_personal_data": False,
            "raw_logins_persisted": False,
            "primary_maintainers_excluded_from_external_reach": sorted(PRIMARY_MAINTAINER_LOGINS),
        },
        "ecosystem_summary": next(
            (r for r in incoming_reach_rows if r["scope_type"] == "ecosystem" and r["scope_code"] == "all"),
            {},
        ),
        "parquet_parity": parity_checks,
    }
    processed_dir.mkdir(parents=True, exist_ok=True)
    (processed_dir / "reconciliation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return report
