"""Tests for datos-bo-stats standalone web dashboard compiler, strict CSP, and content compliance."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = REPO_ROOT / "web"
BUILD_SCRIPT = WEB_DIR / "build.py"

EXPECTED_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; connect-src 'self'; font-src 'self' data:; "
    "object-src 'none'; base-uri 'self';"
)


def _run_build(out_dir: Path, snapshot_arg: str | None = None) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(BUILD_SCRIPT), "--out-dir", str(out_dir)]
    if snapshot_arg is not None:
        cmd.extend(["--catalog-snapshot", snapshot_arg])
    return subprocess.run(cmd, cwd=REPO_ROOT, check=True, capture_output=True, text=True)


def test_web_build_with_catalog_snapshot_emits_enriched_metrics(tmp_path: Path) -> None:
    out_dir = tmp_path / "dist"
    _run_build(out_dir)

    metrics_path = out_dir / "data" / "metrics.json"
    assert metrics_path.is_file()
    payload = json.loads(metrics_path.read_text(encoding="utf-8"))

    # Block 4: Quality metrics match real 41-bundle catalog + live repo metrics
    quality = payload["quality"]
    assert quality["bundles_total"] == 41
    assert quality["bundles_validated_ok"] == 41
    assert quality["nodes_total"] == 1225
    assert quality["variables_total"] == 15414
    assert quality["repos_tracked"] >= 30
    assert quality["repos_available"] >= 28
    assert quality["repos_with_license"] >= 1
    assert len(quality["licenses_distribution"]) >= 1
    assert len(quality["quality_score_buckets"]) == 5

    # Block 5: Package participation
    participation = payload["package_participation"]
    assert participation["totals"]["bundles"] == 41
    assert participation["totals"]["nodes"] == 1225
    assert participation["totals"]["variables"] == 15414
    assert len(participation["items"]) == 41

    # Block 6: Relationship graph
    graph = payload["relationship_graph"]
    assert graph["stats"]["total_bundles"] == 41
    assert graph["stats"]["connected_bundles"] >= 20
    assert graph["stats"]["edges_count"] >= 50
    assert len(graph["nodes"]) == 41
    assert len(graph["edges"]) == graph["stats"]["edges_count"]
    assert len(graph["bridging_entities"]) >= 1

    # Block 7: Institutions, curators & live repo owners
    inst = payload["institutions_and_authors"]
    assert inst["totals"]["unique_publishers"] >= 20
    assert inst["totals"]["unique_curators"] >= 5
    assert inst["totals"]["unique_repo_owners"] >= 4
    assert len(inst["publishers"]) == inst["totals"]["unique_publishers"]
    assert len(inst["curators"]) == inst["totals"]["unique_curators"]
    assert len(inst["repo_owners"]) == inst["totals"]["unique_repo_owners"]


def test_web_build_fallback_without_snapshot_uses_honest_repo_csvs(tmp_path: Path) -> None:
    out_dir = tmp_path / "dist_fallback"
    missing_snapshot = tmp_path / "does_not_exist.json"
    _run_build(out_dir, snapshot_arg=str(missing_snapshot))

    payload = json.loads((out_dir / "data" / "metrics.json").read_text(encoding="utf-8"))

    # All 4 blocks must be present and honestly populated from repo CSVs only
    quality = payload["quality"]
    assert quality["repos_tracked"] == len(payload["repositories"])
    assert quality["bundles_total"] == len(payload["repositories"])
    assert quality["variables_total"] == 0
    assert len(quality["quality_score_buckets"]) == 5
    assert len(quality["licenses_distribution"]) >= 1

    participation = payload["package_participation"]
    assert participation["totals"]["bundles"] == len(payload["repositories"])
    assert len(participation["items"]) == len(payload["repositories"])

    graph = payload["relationship_graph"]
    assert graph["stats"]["total_bundles"] >= 1
    assert graph["stats"]["edges_count"] >= 1
    assert len(graph["bridging_entities"]) >= 1

    inst = payload["institutions_and_authors"]
    assert inst["totals"]["unique_repo_owners"] >= 4
    assert len(inst["repo_owners"]) == inst["totals"]["unique_repo_owners"]
    assert len(inst["publishers"]) >= 4


def test_dist_index_html_enforces_strict_csp_and_external_theme_init(tmp_path: Path) -> None:
    out_dir = tmp_path / "dist_csp"
    _run_build(out_dir)

    index_html = (out_dir / "index.html").read_text(encoding="utf-8")
    theme_init = out_dir / "theme-init.js"

    assert theme_init.is_file()
    assert len(theme_init.read_text(encoding="utf-8").strip()) > 0
    assert (out_dir / "app.js").is_file()
    assert (out_dir / "styles.css").is_file()
    assert (out_dir / ".nojekyll").is_file()

    assert 'http-equiv="Content-Security-Policy"' in index_html
    assert EXPECTED_CSP in index_html
    assert '<script src="./theme-init.js"></script>' in index_html

    # Verify ZERO inline <script> tags (every <script> must have src= and empty body)
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", index_html, flags=re.IGNORECASE | re.DOTALL)
    assert len(scripts) >= 2
    for attrs, body in scripts:
        assert "src=" in attrs.lower(), f"Inline script without src detected: <script{attrs}>"
        assert body.strip() == "", f"Inline script body must be empty, got: {body!r}"


def test_web_assets_contain_zero_forbidden_terms_and_zero_layer1_jargon() -> None:
    forbidden_re = re.compile(r"datacommons|data\s+commons|owid|wikipedia|wikidata", re.IGNORECASE)
    jargon_re = re.compile(r"\b(ODKN|DSSE|ODRL|L0-L3|drift_status)\b|TLP:CLEAR")

    web_files = [
        WEB_DIR / "index.html",
        WEB_DIR / "theme-init.js",
        WEB_DIR / "app.js",
        WEB_DIR / "styles.css",
        WEB_DIR / "build.py",
    ]
    for path in web_files:
        text = path.read_text(encoding="utf-8")
        match = forbidden_re.search(text)
        assert match is None, f"Forbidden term {match.group(0)!r} found in {path.name}"

    for ui_path in (WEB_DIR / "index.html", WEB_DIR / "theme-init.js", WEB_DIR / "app.js"):
        text = ui_path.read_text(encoding="utf-8")
        jmatch = jargon_re.search(text)
        assert jmatch is None, f"Layer-1 technical jargon {jmatch.group(0)!r} found in {ui_path.name}"
