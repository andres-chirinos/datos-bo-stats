"""Polite sequential extractor for GitHub public stats, Traffic API, PyPI, and Zenodo."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .discover import DiscoveredRepo, DiscoveryResult
from .github_client import GitHubApiClient, PoliteHttpClient

PRIMARY_MAINTAINER_LOGINS = {"andres-chirinos"}


def is_bot_actor(login: str, actor_type: str = "") -> bool:
    low = (login or "").lower()
    if (actor_type or "").lower() == "bot":
        return True
    return low.endswith("[bot]") or low.endswith("-bot") or low in {"dependabot", "renovate", "github-actions"}


def _extract_repo(gh: GitHubApiClient, repo_info: DiscoveredRepo, owner_scope: str = "andres-chirinos") -> dict[str, Any]:
    declared = repo_info.declared_full_name
    meta_res = gh.get(f"repos/{declared}")
    if not meta_res.ok or not isinstance(meta_res.data, dict):
        status = "not_found" if meta_res.status_code == 404 else f"http_{meta_res.status_code}"
        return {
            "declared_full_name": declared,
            "resolved_full_name": None,
            "redirected": False,
            "extraction_status": status,
            "stargazers_access_status": "skipped_repo_unavailable",
            "error": meta_res.error,
            "ecosystem_role": repo_info.ecosystem_role,
            "federation_status": repo_info.federation_status,
            "bundle_ids": repo_info.bundle_ids,
            "metadata": None,
            "stargazers": [],
            "forks": [],
            "contributors": [],
            "issues": [],
            "releases": [],
            "traffic": {
                "status": "skipped_repo_unavailable",
                "views": [],
                "clones": [],
                "referrers": [],
                "paths": [],
            },
        }

    meta = meta_res.data
    resolved = str(meta.get("full_name", declared))
    redirected = resolved.lower() != declared.lower()

    # 1. Stargazers with timestamps (skip when stargazers_count == 0)
    stargazers = []
    if int(meta.get("stargazers_count", 0)) == 0:
        stargazers_status = "ok"
    else:
        stars_res = gh.get(
            f"repos/{resolved}/stargazers",
            accept="application/vnd.github.star+json",
            paginate=True,
        )
        if stars_res.ok and isinstance(stars_res.data, list):
            stargazers_status = "ok"
            for item in stars_res.data:
                if not isinstance(item, dict):
                    continue
                user = item.get("user") or {}
                login = str(user.get("login", ""))
                if login:
                    stargazers.append(
                        {
                            "login": login,
                            "type": str(user.get("type", "User")),
                            "starred_at": str(item.get("starred_at", "")),
                        }
                    )
        else:
            stargazers_status = "forbidden_token_scope" if stars_res.status_code in (401, 403) else f"http_{stars_res.status_code}"

    # 2. Forks with timestamps (skip when forks_count == 0)
    forks = []
    if int(meta.get("forks_count", 0)) > 0:
        forks_res = gh.get(f"repos/{resolved}/forks", paginate=True)
        if forks_res.ok and isinstance(forks_res.data, list):
            for item in forks_res.data:
                if not isinstance(item, dict):
                    continue
                owner = item.get("owner") or {}
                login = str(owner.get("login", ""))
                if login:
                    forks.append(
                        {
                            "login": login,
                            "type": str(owner.get("type", "User")),
                            "created_at": str(item.get("created_at", "")),
                        }
                    )

    # 3. Contributors
    contrib_res = gh.get(f"repos/{resolved}/contributors", paginate=True)
    contributors = []
    if contrib_res.ok and isinstance(contrib_res.data, list):
        for item in contrib_res.data:
            if not isinstance(item, dict):
                continue
            login = str(item.get("login", ""))
            if login:
                contributors.append(
                    {
                        "login": login,
                        "type": str(item.get("type", "User")),
                        "contributions": int(item.get("contributions", 0)),
                    }
                )

    # 4. Issues & Pull Requests (GitHub /issues returns both)
    issues_res = gh.get(f"repos/{resolved}/issues?state=all", paginate=True)
    issues = []
    if issues_res.ok and isinstance(issues_res.data, list):
        for item in issues_res.data:
            if not isinstance(item, dict):
                continue
            user = item.get("user") or {}
            login = str(user.get("login", ""))
            if login:
                issues.append(
                    {
                        "login": login,
                        "type": str(user.get("type", "User")),
                        "is_pr": "pull_request" in item,
                        "state": str(item.get("state", "")),
                        "created_at": str(item.get("created_at", "")),
                    }
                )

    # 5. Releases & download counts
    releases_res = gh.get(f"repos/{resolved}/releases", paginate=True)
    releases = []
    if releases_res.ok and isinstance(releases_res.data, list):
        for rel in releases_res.data:
            if not isinstance(rel, dict):
                continue
            assets = []
            for asset in rel.get("assets") or []:
                assets.append(
                    {
                        "name": str(asset.get("name", "")),
                        "download_count": int(asset.get("download_count", 0)),
                        "size": int(asset.get("size", 0)),
                        "content_type": str(asset.get("content_type", "")),
                    }
                )
            releases.append(
                {
                    "tag_name": str(rel.get("tag_name", "")),
                    "name": str(rel.get("name", "")),
                    "published_at": str(rel.get("published_at", "")),
                    "assets": assets,
                }
            )

    # 6. GitHub Traffic API (requires push/admin scope; only attempted gracefully)
    resolved_owner = resolved.split("/", 1)[0].lower()
    views_res = gh.get(f"repos/{resolved}/traffic/views", use_traffic_token=True)
    clones_res = gh.get(f"repos/{resolved}/traffic/clones", use_traffic_token=True)
    if views_res.ok and clones_res.ok:
        ref_res = gh.get(f"repos/{resolved}/traffic/popular/referrers", use_traffic_token=True)
        path_res = gh.get(f"repos/{resolved}/traffic/popular/paths", use_traffic_token=True)
        traffic_payload = {
            "status": "ok",
            "views": (views_res.data or {}).get("views", []) if isinstance(views_res.data, dict) else [],
            "clones": (clones_res.data or {}).get("clones", []) if isinstance(clones_res.data, dict) else [],
            "referrers": ref_res.data if (ref_res.ok and isinstance(ref_res.data, list)) else [],
            "paths": path_res.data if (path_res.ok and isinstance(path_res.data, list)) else [],
        }
    else:
        if resolved_owner != owner_scope.lower():
            t_status = "forbidden_external_owner"
        elif views_res.status_code == 403 or clones_res.status_code == 403:
            t_status = "forbidden_token_scope"
        else:
            t_status = f"http_{views_res.status_code or clones_res.status_code}"
        traffic_payload = {
            "status": t_status,
            "views": [],
            "clones": [],
            "referrers": [],
            "paths": [],
        }

    license_obj = meta.get("license") or {}
    return {
        "declared_full_name": declared,
        "resolved_full_name": resolved,
        "redirected": redirected,
        "extraction_status": "redirected" if redirected else "ok",
        "stargazers_access_status": stargazers_status,
        "error": None,
        "ecosystem_role": repo_info.ecosystem_role,
        "federation_status": repo_info.federation_status,
        "bundle_ids": repo_info.bundle_ids,
        "metadata": {
            "id": meta.get("id"),
            "full_name": resolved,
            "owner": resolved.split("/", 1)[0],
            "name": resolved.split("/", 1)[1],
            "html_url": str(meta.get("html_url", "")),
            "description": str(meta.get("description") or ""),
            "stargazers_count": int(meta.get("stargazers_count", 0)),
            "forks_count": int(meta.get("forks_count", 0)),
            "subscribers_count": int(meta.get("subscribers_count", 0)),
            "open_issues_count": int(meta.get("open_issues_count", 0)),
            "size_kb": int(meta.get("size", 0)),
            "language": str(meta.get("language") or ""),
            "license_spdx": str(license_obj.get("spdx_id") or ""),
            "default_branch": str(meta.get("default_branch") or "main"),
            "created_at": str(meta.get("created_at") or ""),
            "updated_at": str(meta.get("updated_at") or ""),
            "pushed_at": str(meta.get("pushed_at") or ""),
            "archived": bool(meta.get("archived", False)),
            "disabled": bool(meta.get("disabled", False)),
            "has_pages": bool(meta.get("has_pages", False)),
            "topics": list(meta.get("topics") or []),
        },
        "stargazers": stargazers,
        "forks": forks,
        "contributors": contributors,
        "issues": issues,
        "releases": releases,
        "traffic": traffic_payload,
    }


def _extract_pypi(http: PoliteHttpClient, package: str) -> dict[str, Any]:
    meta_res = http.get_json(f"https://pypi.org/pypi/{package}/json")
    recent_res = http.get_json(f"https://pypistats.org/api/packages/{package}/recent")
    overall_res = http.get_json(f"https://pypistats.org/api/packages/{package}/overall")

    version = ""
    if meta_res.ok and isinstance(meta_res.data, dict):
        version = str((meta_res.data.get("info") or {}).get("version", ""))

    recent = (recent_res.data or {}).get("data", {}) if (recent_res.ok and isinstance(recent_res.data, dict)) else {}
    overall = (overall_res.data or {}).get("data", []) if (overall_res.ok and isinstance(overall_res.data, dict)) else []

    status = "ok" if (meta_res.ok and overall_res.ok) else ("not_found" if meta_res.status_code == 404 else "partial")
    return {
        "package": package,
        "status": status,
        "latest_version": version,
        "recent": recent,
        "overall": overall,
    }


def _extract_zenodo(http: PoliteHttpClient, record_id: str) -> dict[str, Any]:
    res = http.get_json(f"https://zenodo.org/api/records/{record_id}")
    if not res.ok or not isinstance(res.data, dict):
        return {
            "record_id": record_id,
            "status": f"http_{res.status_code}",
            "doi": f"10.5281/zenodo.{record_id}",
            "title": "",
            "stats": {},
        }
    stats = res.data.get("stats") or {}
    meta = res.data.get("metadata") or {}
    return {
        "record_id": record_id,
        "status": "ok",
        "doi": str(res.data.get("doi") or f"10.5281/zenodo.{record_id}"),
        "title": str(meta.get("title") or ""),
        "stats": {
            "views": int(stats.get("views", 0)),
            "unique_views": int(stats.get("unique_views", 0)),
            "downloads": int(stats.get("downloads", 0)),
            "unique_downloads": int(stats.get("unique_downloads", 0)),
        },
    }


def run_extraction(
    discovery: DiscoveryResult,
    gh: GitHubApiClient,
    raw_dir: Path,
) -> Path:
    """Run full sequential extraction and write ephemeral actor cache + zero-PII manifest."""
    captured_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    snapshot_date = captured_at[:10]

    repos_out = []
    for repo in discovery.repositories:
        repos_out.append(_extract_repo(gh, repo))

    http = PoliteHttpClient(delay_seconds=0.35)
    pypi_out = [_extract_pypi(http, pkg) for pkg in discovery.pypi_packages]
    zenodo_out = [_extract_zenodo(http, rid) for rid in discovery.zenodo_record_ids]

    full_snapshot = {
        "schema_version": "1.0",
        "captured_at": captured_at,
        "snapshot_date": snapshot_date,
        "discovery": discovery.to_dict(),
        "repositories": repos_out,
        "pypi": pypi_out,
        "zenodo": zenodo_out,
    }

    cache_dir = raw_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / "latest_snapshot.json"
    cache_bytes = (json.dumps(full_snapshot, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    cache_path.write_bytes(cache_bytes)

    # Zero-PII public manifest committed to data/raw/manifest.json
    sanitized_repos = [
        {
            "declared_full_name": r["declared_full_name"],
            "resolved_full_name": r["resolved_full_name"],
            "ecosystem_role": r["ecosystem_role"],
            "extraction_status": r["extraction_status"],
            "traffic_status": r["traffic"]["status"],
            "stargazers_fetched": len(r["stargazers"]),
            "forks_fetched": len(r["forks"]),
            "contributors_fetched": len(r["contributors"]),
            "issues_fetched": len(r["issues"]),
            "releases_fetched": len(r["releases"]),
        }
        for r in repos_out
    ]
    manifest = {
        "schema_version": "1.0",
        "captured_at": captured_at,
        "snapshot_date": snapshot_date,
        "source_mode": discovery.source_mode,
        "datos_bo_ref": discovery.datos_bo_ref,
        "privacy_note": "Raw per-user GitHub logins are processed strictly in ephemeral local cache (data/raw/cache/, gitignored) and never persisted to version control.",
        "ephemeral_cache_sha256": hashlib.sha256(cache_bytes).hexdigest(),
        "repositories_discovered": len(repos_out),
        "repositories_ok": sum(1 for r in repos_out if r["extraction_status"] == "ok"),
        "repositories_redirected": sum(1 for r in repos_out if r["extraction_status"] == "redirected"),
        "repositories_not_found": sum(1 for r in repos_out if r["extraction_status"] == "not_found"),
        "traffic_ok": sum(1 for r in repos_out if r["traffic"]["status"] == "ok"),
        "pypi_packages": [{"package": p["package"], "status": p["status"], "latest_version": p["latest_version"]} for p in pypi_out],
        "zenodo_records": [{"record_id": z["record_id"], "status": z["status"], "doi": z["doi"]} for z in zenodo_out],
        "repositories": sanitized_repos,
    }
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return cache_path
