"""Automatic discovery of all repositories, Zenodo DOIs, and PyPI packages in datos-bo."""

from __future__ import annotations

import base64
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .github_client import GitHubApiClient

GITHUB_URL_RE = re.compile(
    r"https?://(?:raw\.githubusercontent\.com|github\.com)/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)"
)
ZENODO_DOI_RE = re.compile(r"zenodo\.(\d+)")
IGNORED_REPO_SEGMENTS = {"blob", "tree", "raw", "issues", "pulls", "releases", "actions"}

CORE_REPOS = [
    {
        "declared_full_name": "andres-chirinos/datos-bo",
        "ecosystem_role": "core_hub",
        "federation_status": "core",
        "bundle_ids": ["datos-bo"],
        "notes": "Catálogo abierto federado DataMesh Bolivia, portal estático y librería Python datos-bo.",
    },
    {
        "declared_full_name": "andres-chirinos/odkn",
        "ecosystem_role": "core_standard",
        "federation_status": "core",
        "bundle_ids": ["odkn"],
        "notes": "Especificación, esquemas y CLI oficial de Open Data Knowledge Network (ODKN v0.4).",
    },
]

DEFAULT_PYPI_PACKAGES = ["datos-bo", "odkn"]


@dataclass
class DiscoveredRepo:
    declared_full_name: str
    owner: str
    repo: str
    ecosystem_role: str
    federation_status: str
    bundle_ids: list[str] = field(default_factory=list)
    subpath: str = ""
    declared_sha: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoveryResult:
    source_mode: str
    datos_bo_ref: str
    repositories: list[DiscoveredRepo]
    zenodo_record_ids: list[str]
    pypi_packages: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_mode": self.source_mode,
            "datos_bo_ref": self.datos_bo_ref,
            "repositories": [r.to_dict() for r in self.repositories],
            "zenodo_record_ids": self.zenodo_record_ids,
            "pypi_packages": self.pypi_packages,
        }


def _parse_repo_from_url(url: str) -> str | None:
    m = GITHUB_URL_RE.search(url or "")
    if not m:
        return None
    owner, repo = m.group(1), m.group(2).removesuffix(".git")
    if repo in IGNORED_REPO_SEGMENTS:
        return None
    return f"{owner}/{repo}"


def _extract_repos_from_text(text: str) -> set[str]:
    found: set[str] = set()
    for m in GITHUB_URL_RE.finditer(text or ""):
        owner, repo = m.group(1), m.group(2).removesuffix(".git")
        if repo not in IGNORED_REPO_SEGMENTS:
            found.add(f"{owner}/{repo}")
    return found


def _merge_repo(
    registry: dict[str, DiscoveredRepo],
    full_name: str,
    ecosystem_role: str,
    federation_status: str,
    bundle_id: str,
    subpath: str = "",
    declared_sha: str = "",
    notes: str = "",
) -> None:
    key = full_name.lower()
    owner, repo = full_name.split("/", 1)
    role_priority = {
        "core_hub": 0,
        "core_standard": 1,
        "external_bundle": 2,
        "local_bundle_upstream": 3,
    }
    if key not in registry:
        registry[key] = DiscoveredRepo(
            declared_full_name=full_name,
            owner=owner,
            repo=repo,
            ecosystem_role=ecosystem_role,
            federation_status=federation_status,
            bundle_ids=[bundle_id] if bundle_id else [],
            subpath=subpath,
            declared_sha=declared_sha,
            notes=notes,
        )
        return

    existing = registry[key]
    if bundle_id and bundle_id not in existing.bundle_ids:
        existing.bundle_ids.append(bundle_id)
    if role_priority[ecosystem_role] < role_priority[existing.ecosystem_role]:
        existing.ecosystem_role = ecosystem_role
        existing.federation_status = federation_status
        if subpath:
            existing.subpath = subpath
        if declared_sha:
            existing.declared_sha = declared_sha
        if notes:
            existing.notes = notes


def discover_from_local(datos_bo_path: Path) -> DiscoveryResult:
    """Discover ecosystem assets from a local checkout of andres-chirinos/datos-bo."""
    registry: dict[str, DiscoveredRepo] = {}
    for core in CORE_REPOS:
        _merge_repo(
            registry,
            full_name=core["declared_full_name"],
            ecosystem_role=core["ecosystem_role"],
            federation_status=core["federation_status"],
            bundle_id=core["bundle_ids"][0],
            notes=core["notes"],
        )

    bundles_yaml = yaml.safe_load((datos_bo_path / "bundles.yaml").read_text(encoding="utf-8"))
    for ext in bundles_yaml.get("external", []):
        full_name = _parse_repo_from_url(ext.get("repo", ""))
        if not full_name:
            continue
        _merge_repo(
            registry,
            full_name=full_name,
            ecosystem_role="external_bundle",
            federation_status=str(ext.get("status", "unknown")),
            bundle_id=str(ext.get("id", "")),
            subpath=str(ext.get("subpath", "")),
            declared_sha=str(ext.get("sha", "")),
            notes=str(ext.get("notes", "")),
        )

    local_dir = datos_bo_path / "knowledge" / "bundles"
    if local_dir.is_dir():
        for bundle_dir in sorted(local_dir.iterdir()):
            if not bundle_dir.is_dir():
                continue
            found_repos: set[str] = set()
            for path in bundle_dir.rglob("*"):
                if path.is_file() and path.suffix in (".md", ".yaml", ".yml", ".json"):
                    found_repos.update(_extract_repos_from_text(path.read_text(encoding="utf-8", errors="ignore")))
            for full_name in sorted(found_repos):
                _merge_repo(
                    registry,
                    full_name=full_name,
                    ecosystem_role="local_bundle_upstream",
                    federation_status="local_upstream",
                    bundle_id=bundle_dir.name,
                    notes=f"Repositorio upstream referenciado por el bundle local '{bundle_dir.name}' en datos-bo.",
                )

    zenodo_ids: set[str] = set()
    portal_cfg_path = datos_bo_path / "config" / "portal.config.json"
    if portal_cfg_path.is_file():
        portal_cfg = json.loads(portal_cfg_path.read_text(encoding="utf-8"))
        for m in ZENODO_DOI_RE.finditer(str(portal_cfg.get("doi_url", ""))):
            zenodo_ids.add(m.group(1))

    repos_sorted = sorted(
        registry.values(),
        key=lambda r: (
            {"core_hub": 0, "core_standard": 1, "external_bundle": 2, "local_bundle_upstream": 3}[r.ecosystem_role],
            r.declared_full_name.lower(),
        ),
    )
    for r in repos_sorted:
        r.bundle_ids.sort()

    return DiscoveryResult(
        source_mode="local_checkout",
        datos_bo_ref=str(datos_bo_path),
        repositories=repos_sorted,
        zenodo_record_ids=sorted(zenodo_ids),
        pypi_packages=list(DEFAULT_PYPI_PACKAGES),
    )


def discover_from_github(gh: GitHubApiClient, datos_bo_repo: str = "andres-chirinos/datos-bo") -> DiscoveryResult:
    """Discover ecosystem assets directly from GitHub API without needing a local clone."""
    registry: dict[str, DiscoveredRepo] = {}
    for core in CORE_REPOS:
        _merge_repo(
            registry,
            full_name=core["declared_full_name"],
            ecosystem_role=core["ecosystem_role"],
            federation_status=core["federation_status"],
            bundle_id=core["bundle_ids"][0],
            notes=core["notes"],
        )

    # 1. Read bundles.yaml
    res_bundles = gh.get(f"repos/{datos_bo_repo}/contents/bundles.yaml")
    if res_bundles.ok and isinstance(res_bundles.data, dict) and "content" in res_bundles.data:
        raw_yaml = base64.b64decode(res_bundles.data["content"]).decode("utf-8")
        bundles_yaml = yaml.safe_load(raw_yaml)
        for ext in bundles_yaml.get("external", []):
            full_name = _parse_repo_from_url(ext.get("repo", ""))
            if not full_name:
                continue
            _merge_repo(
                registry,
                full_name=full_name,
                ecosystem_role="external_bundle",
                federation_status=str(ext.get("status", "unknown")),
                bundle_id=str(ext.get("id", "")),
                subpath=str(ext.get("subpath", "")),
                declared_sha=str(ext.get("sha", "")),
                notes=str(ext.get("notes", "")),
            )

    # 2. Read portal.config.json for Zenodo DOI
    zenodo_ids: set[str] = set()
    res_portal = gh.get(f"repos/{datos_bo_repo}/contents/config/portal.config.json")
    if res_portal.ok and isinstance(res_portal.data, dict) and "content" in res_portal.data:
        portal_cfg = json.loads(base64.b64decode(res_portal.data["content"]).decode("utf-8"))
        for m in ZENODO_DOI_RE.finditer(str(portal_cfg.get("doi_url", ""))):
            zenodo_ids.add(m.group(1))

    # 3. Scan knowledge/bundles/* tree for upstream GitHub references
    res_tree = gh.get(f"repos/{datos_bo_repo}/git/trees/main?recursive=1")
    if res_tree.ok and isinstance(res_tree.data, dict):
        for entry in res_tree.data.get("tree", []):
            path = str(entry.get("path", ""))
            if not path.startswith("knowledge/bundles/") or entry.get("type") != "blob":
                continue
            if not path.endswith((".md", ".yaml", ".yml", ".json")):
                continue
            parts = path.split("/")
            if len(parts) < 4:
                continue
            bundle_id = parts[2]
            # Only inspect metadata/index/dataset/datapackage descriptors to keep API calls polite
            fname = parts[-1]
            if fname not in ("index.md", "dataset.md", "datapackage.yaml") and "/datasets/" not in path:
                continue
            res_blob = gh.get(f"repos/{datos_bo_repo}/contents/{path}")
            if not (res_blob.ok and isinstance(res_blob.data, dict) and "content" in res_blob.data):
                continue
            text = base64.b64decode(res_blob.data["content"]).decode("utf-8", errors="ignore")
            for full_name in sorted(_extract_repos_from_text(text)):
                _merge_repo(
                    registry,
                    full_name=full_name,
                    ecosystem_role="local_bundle_upstream",
                    federation_status="local_upstream",
                    bundle_id=bundle_id,
                    notes=f"Repositorio upstream referenciado por el bundle local '{bundle_id}' en datos-bo.",
                )

    repos_sorted = sorted(
        registry.values(),
        key=lambda r: (
            {"core_hub": 0, "core_standard": 1, "external_bundle": 2, "local_bundle_upstream": 3}[r.ecosystem_role],
            r.declared_full_name.lower(),
        ),
    )
    for r in repos_sorted:
        r.bundle_ids.sort()

    return DiscoveryResult(
        source_mode="github_api",
        datos_bo_ref=f"https://github.com/{datos_bo_repo}",
        repositories=repos_sorted,
        zenodo_record_ids=sorted(zenodo_ids),
        pypi_packages=list(DEFAULT_PYPI_PACKAGES),
    )
