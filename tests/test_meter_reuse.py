"""Offline checks for the electricity benchmark. No cloud credentials used."""
import base64
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import benchmark_meter_reuse as meter
from workbench.cloud import CloudError


def test_workbench_snapshot_is_pinned_and_links_only_verified_hits():
    assets = Path(__file__).resolve().parents[1] / "web/demo/assets"
    raw = (assets / "meter-20261213.json").read_bytes()
    fingerprint = base64.b64encode(hashlib.sha256(raw).digest()).decode()
    assert "sha256-" + fingerprint in (assets / "meter-benchmark.js").read_text()
    data = json.loads(raw)
    assert Counter(pair["scenario"] for pair in data["pairs"]) == {
        "replay": 8, "rerank": 8, "new_input": 1, "new_version": 1, "force": 1,
    }
    for pair in data["pairs"]:
        full, policy = pair["full"], pair["policy"]
        assert pair["ok"] and full["top"] == policy["top"]
        assert full["events"] == ["sum_wh"]
        if pair["scenario"] in {"replay", "rerank"}:
            assert policy["events"] == [] and policy["reason"] == "verified_obs"
            assert policy["source_id"] == data["source_id"]
            assert policy["totals_sha256"] == data["publish"]["receipt"]["sha256"]
        else:
            assert policy["events"] == ["sum_wh"] and policy["source_id"] is None


def test_wh_sum_and_tie_break():
    events = []
    totals = meter.aggregate(b"B,3\nA,4\nC,1\nB,1\n", events)
    assert events == ["sum_wh"]
    assert totals == {"A": 4, "B": 4, "C": 1}
    assert meter.rank(totals, 2) == [("A", 4), ("B", 4)]


def test_invalid_source_never_reads_obs():
    services = SimpleNamespace(index=Mock(), artifacts=Mock())
    services.index.lookup.return_value = (
        {"state": "finished", "algorithm": "v1", "input_sha256": "a",
         "outputs": {"artifacts": {"meter_totals_wh": "other"}}}, {"id": {}}
    )
    for key, version, reason in [("b", "v1", "input_changed"), ("a", "v2", "version_changed"),
                                 ("a", "v1", "missing_receipt")]:
        assert meter.candidate(services, "id", key, version) == (None, reason)
    services.index.lookup.side_effect = CloudError(404, "absent")
    assert meter.candidate(services, "id", "a", "v1") == (None, "missing_index")
    services.index.lookup.side_effect = CloudError(403, "forbidden")
    with pytest.raises(CloudError, match="forbidden"):
        meter.candidate(services, "id", "a", "v1")
    services.artifacts.read.assert_not_called()


def test_read_error_cannot_count_as_a_hit():
    services = SimpleNamespace(index=Mock(), artifacts=Mock())
    services.index.lookup.return_value = (
        {"state": "finished", "algorithm": "v1", "input_sha256": "a",
         "outputs": {"artifacts": {"meter_totals_wh": "id"}}}, {"id": {"bytes": 120}}
    )
    services.artifacts.read.side_effect = CloudError(502, "checksum mismatch")
    with pytest.raises(CloudError, match="checksum mismatch"):
        meter.candidate(services, "id", "a", "v1")


def test_failed_archive_is_terminal_and_source_is_not_overwritten():
    services = Mock()
    services.index.lookup.side_effect = CloudError(404, "new source")
    services.artifacts.archive.side_effect = CloudError(502, "archive failed")
    with pytest.raises(CloudError, match="archive failed"):
        meter.publish(services, "id", b"A,5\n", {"A": 5})
    assert [call.args[0]["state"] for call in services.record.call_args_list] == ["running", "failed"]
    services.index.attach.assert_not_called()
    services.index.lookup.side_effect = None
    services.index.lookup.return_value = ({"state": "failed"}, {})
    with pytest.raises(ValueError, match="already exists"):
        meter.publish(services, "id", b"A,5\n", {"A": 5})
    services.artifacts.archive.assert_called_once()
