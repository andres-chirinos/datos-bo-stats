"""Synchronize ODKN bundle SHA-256 checksums, temporal coverage, and Layer 2/3 sidecars."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

DATA_CONCEPTS = [
    {
        "concept_id": "classifications/ecosystem_roles",
        "csv": "classifications/ecosystem_roles.csv",
        "schema": "classifications/classification.schema.json",
        "datapackage": "classifications/datapackage.yaml",
        "date_column": None,
    },
    {
        "concept_id": "classifications/repositorios_datos_bo",
        "csv": "classifications/repositorios_datos_bo.csv",
        "schema": "classifications/classification.schema.json",
        "datapackage": "classifications/datapackage.yaml",
        "date_column": None,
    },
    {
        "concept_id": "crosswalks/repo_identificadores",
        "csv": "crosswalks/repo_identificadores.csv",
        "schema": "crosswalks/repo_identificadores.schema.json",
        "datapackage": "crosswalks/datapackage.yaml",
        "date_column": None,
    },
    {
        "concept_id": "datasets/repo_metrics_snapshots",
        "csv": "datasets/repo_metrics_snapshots.csv",
        "schema": "datasets/repo_metrics_snapshots.schema.json",
        "datapackage": "datasets/datapackage.yaml",
        "date_column": "snapshot_date",
    },
    {
        "concept_id": "datasets/ecosystem_reach_snapshots",
        "csv": "datasets/ecosystem_reach_snapshots.csv",
        "schema": "datasets/ecosystem_reach_snapshots.schema.json",
        "datapackage": "datasets/datapackage.yaml",
        "date_column": "snapshot_date",
    },
    {
        "concept_id": "datasets/engagement_events_daily",
        "csv": "datasets/engagement_events_daily.csv",
        "schema": "datasets/engagement_events_daily.schema.json",
        "datapackage": "datasets/datapackage.yaml",
        "date_column": "event_date",
    },
    {
        "concept_id": "datasets/traffic_daily",
        "csv": "datasets/traffic_daily.csv",
        "schema": "datasets/traffic_daily.schema.json",
        "datapackage": "datasets/datapackage.yaml",
        "date_column": "traffic_date",
    },
    {
        "concept_id": "datasets/external_distributions_daily",
        "csv": "datasets/external_distributions_daily.csv",
        "schema": "datasets/external_distributions_daily.schema.json",
        "datapackage": "datasets/datapackage.yaml",
        "date_column": "metric_date",
    },
]

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.DOTALL)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _date_bounds(csv_path: Path, date_col: str) -> tuple[str, str] | None:
    if not csv_path.is_file():
        return None
    dates: list[str] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            v = (row.get(date_col) or "").strip()
            if len(v) == 10:
                dates.append(v)
    if not dates:
        return None
    return min(dates), max(dates)


def _update_concept_frontmatter(md_path: Path, knowledge_dir: Path, date_bounds: tuple[str, str] | None) -> None:
    if not md_path.is_file():
        return
    raw = md_path.read_text(encoding="utf-8")
    m = FRONTMATTER_RE.match(raw)
    if not m:
        return
    fm_text, body = m.group(1), m.group(2)
    fm: dict[str, Any] = yaml.safe_load(fm_text)
    x_odkn = fm.get("x-odkn")
    if isinstance(x_odkn, dict):
        for section in ("metadata", "contracts", "distributions"):
            entries = x_odkn.get(section)
            if not isinstance(entries, list):
                continue
            for item in entries:
                if isinstance(item, dict) and isinstance(item.get("path"), str):
                    rel = item["path"].lstrip("/")
                    target = knowledge_dir / rel
                    if target.is_file():
                        item["sha256"] = _sha256(target)
        if date_bounds and isinstance(x_odkn.get("coverage"), dict):
            temporal = x_odkn["coverage"].get("temporal")
            if isinstance(temporal, dict):
                temporal["start"] = date_bounds[0]
                temporal["end"] = date_bounds[1]

    new_fm = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True, width=120).strip()
    md_path.write_text(f"---\n{new_fm}\n---\n{body}", encoding="utf-8", newline="\n")


def _write_sidecars(knowledge_dir: Path) -> None:
    access_root = knowledge_dir / ".odkn" / "access"
    policy_root = knowledge_dir / ".odkn" / "policy"

    for spec in DATA_CONCEPTS:
        cid = spec["concept_id"]
        csv_path = knowledge_dir / spec["csv"]
        if not csv_path.is_file():
            continue
        size_bytes = csv_path.stat().st_size
        max_hint = max(65536, int(size_bytes * 4))
        res_id = f"{Path(spec['csv']).stem.replace('_', '-')}-csv"

        access_doc = {
            "schema_version": "0.4",
            "concept_id": cid,
            "resources": [
                {
                    "id": res_id,
                    "access_kind": "tabular-descriptor",
                    "distribution_ref": spec["csv"],
                    "contract_ref": spec["schema"],
                    "connector_id": "duckdb-tabular",
                    "max_bytes_hint": max_hint,
                }
            ],
        }
        access_file = access_root / f"{cid}.access.json"
        access_file.parent.mkdir(parents=True, exist_ok=True)
        access_file.write_text(json.dumps(access_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

        policy_doc = {
            "schema_version": "0.3",
            "concept_id": cid,
            "authoritative": False,
            "access_tier_hint": "L0",
            "client_guardrails": {
                "allow_external_llm_context": True,
                "has_personal_data": False,
            },
        }
        policy_file = policy_root / f"{cid}.policy.json"
        policy_file.parent.mkdir(parents=True, exist_ok=True)
        policy_file.write_text(json.dumps(policy_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def sync_bundle_metadata(repo_root: Path, run_odkn_cli: bool = True) -> None:
    """Refresh all SHA-256 checksums, temporal bounds, .odkn sidecars, and drift profiles."""
    knowledge_dir = repo_root / "knowledge"
    for spec in DATA_CONCEPTS:
        bounds = _date_bounds(knowledge_dir / spec["csv"], spec["date_column"]) if spec["date_column"] else None
        _update_concept_frontmatter(knowledge_dir / f"{spec['concept_id']}.md", knowledge_dir, bounds)
    _write_sidecars(knowledge_dir)

    if run_odkn_cli:
        odkn_bin = shutil.which("odkn")
        if odkn_bin:
            subprocess.run([odkn_bin, "profile", str(knowledge_dir)], check=False)
            subprocess.run([odkn_bin, "schema-index", str(knowledge_dir)], check=False)
