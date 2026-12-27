"""Unit and integration tests for datos-bo-stats pipeline and ODKN artifacts."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import duckdb
import pyarrow.parquet as pq

from datos_bo_stats.extract import is_bot_actor
from datos_bo_stats.transform import _merge_by_key

REPO_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = REPO_ROOT / "knowledge"
PROCESSED = REPO_ROOT / "data" / "processed"
RAW = REPO_ROOT / "data" / "raw"


def test_bot_detection() -> None:
    assert is_bot_actor("dependabot[bot]", "Bot")
    assert is_bot_actor("github-actions[bot]", "User")
    assert is_bot_actor("renovate", "User")
    assert not is_bot_actor("andres-chirinos", "User")
    assert not is_bot_actor("mauforonda", "User")


def test_merge_by_key_preserves_valid_traffic() -> None:
    existing = [
        {"traffic_date": "2026-12-20", "repo_id": "a/b", "views_total": "15", "access_status": "ok"},
    ]
    incoming = [
        {"traffic_date": "2026-12-20", "repo_id": "a/b", "views_total": "", "access_status": "forbidden_token_scope"},
        {"traffic_date": "2026-12-21", "repo_id": "a/b", "views_total": "22", "access_status": "ok"},
    ]
    merged = _merge_by_key(existing, incoming, ("traffic_date", "repo_id"), ("traffic_date", "repo_id"))
    assert len(merged) == 2
    assert merged[0]["views_total"] == "15"
    assert merged[0]["access_status"] == "ok"
    assert merged[1]["views_total"] == "22"


def test_all_csvs_utf8_no_bom_and_lf() -> None:
    csv_files = list(KNOWLEDGE.rglob("*.csv"))
    assert len(csv_files) == 8
    for path in csv_files:
        raw_bytes = path.read_bytes()
        assert not raw_bytes.startswith(b"\xef\xbb\xbf"), f"BOM detected in {path}"
        assert b"\r\n" not in raw_bytes, f"CRLF detected in {path}"
        raw_bytes.decode("utf-8")


def test_reconciliation_zero_silent_drops_and_parquet_parity() -> None:
    report = json.loads((PROCESSED / "reconciliation_report.json").read_text(encoding="utf-8"))
    assert report["zero_silent_drops_verified"] is True
    assert report["privacy_guarantee"]["has_personal_data"] is False
    assert report["privacy_guarantee"]["raw_logins_persisted"] is False
    assert report["repositories_discovered"] >= 25

    for fname, info in report["parquet_parity"].items():
        assert info["parity_verified"] is True
        pq_file = PROCESSED / f"{Path(fname).stem}.parquet"
        assert pq_file.is_file()
        assert pq.read_table(pq_file).num_rows == info["rows"]


def test_crosswalk_invariants_and_referential_integrity() -> None:
    with (KNOWLEDGE / "classifications" / "repositorios_datos_bo.csv").open(encoding="utf-8") as fh:
        canonical_codes = {row["code"] for row in csv.DictReader(fh)}
    with (KNOWLEDGE / "crosswalks" / "repo_identificadores.csv").open(encoding="utf-8") as fh:
        cw_rows = list(csv.DictReader(fh))

    assert len(cw_rows) >= 25
    for row in cw_rows:
        card = row["cardinality"]
        assert card in {"1:1", "1:N", "N:1", "M:N", "1:0", "0:1"}
        if card == "1:0":
            assert row["target_code"] == ""
            assert row["rule_ref"].startswith("/rules/")
        else:
            assert row["target_code"] in canonical_codes


def test_duckdb_adoption_queries_execute() -> None:
    con = duckdb.connect()
    reach_rows = con.execute(
        f"SELECT COUNT(*) FROM read_csv('{KNOWLEDGE / 'datasets' / 'ecosystem_reach_snapshots.csv'}', all_varchar=true)"
    ).fetchone()[0]
    assert reach_rows >= 5

    snap_rows = con.execute(
        f"SELECT COUNT(*) FROM read_csv('{KNOWLEDGE / 'datasets' / 'repo_metrics_snapshots.csv'}', all_varchar=true)"
    ).fetchone()[0]
    assert snap_rows >= 25

    ext_rows = con.execute(
        f"SELECT COUNT(*) FROM read_csv('{KNOWLEDGE / 'datasets' / 'external_distributions_daily.csv'}', all_varchar=true)"
    ).fetchone()[0]
    assert ext_rows >= 1


def test_manifest_has_no_raw_logins() -> None:
    manifest_text = (RAW / "manifest.json").read_text(encoding="utf-8")
    manifest = json.loads(manifest_text)
    assert manifest["repositories_discovered"] >= 25
    assert "stargazers" not in manifest
    assert "forks" not in manifest
