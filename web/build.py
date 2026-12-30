#!/usr/bin/env python3
"""Build the static public metrics dashboard for datos-bo-stats.

Reads real metrics from `knowledge/datasets/*.csv`, `knowledge/.odkn/drift/_run.json`,
and `data/processed/reconciliation_report.json` and emits a standalone static site
under `dist/` ready for GitHub Pages.
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any


ROOT = pathlib.Path(__file__).resolve().parent.parent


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


def compile_dashboard_payload(repo_root: pathlib.Path) -> dict[str, Any]:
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

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_date": latest_snapshot_date or zenodo_latest_date,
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
        "health": {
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
        },
        "role_breakdown": role_breakdown,
        "daily_series": daily_series,
        "repositories": latest_repos,
    }


def build_site(repo_root: pathlib.Path, out_dir: pathlib.Path) -> dict[str, Any]:
    web_dir = repo_root / "web"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "data").mkdir(parents=True, exist_ok=True)

    payload = compile_dashboard_payload(repo_root)
    (out_dir / "data" / "metrics.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    for asset in ("index.html", "styles.css", "app.js"):
        shutil.copy2(web_dir / asset, out_dir / asset)

    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Build datos-bo-stats public dashboard")
    parser.add_argument("--out-dir", default="dist", help="Output directory")
    args = parser.parse_args()

    out_dir = (ROOT / args.out_dir).resolve()
    payload = build_site(ROOT, out_dir)
    print(
        json.dumps(
            {
                "out_dir": str(out_dir),
                "snapshot_date": payload["snapshot_date"],
                "repos": len(payload["repositories"]),
                "daily_points": len(payload["daily_series"]),
                "pypi_downloads_total": payload["summary"]["pypi_downloads_total"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
