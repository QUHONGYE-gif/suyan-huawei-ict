"""Compare metered electricity totals on ECS with reuse of one verified OBS object.

The test has a dedicated project namespace. No AiiDA requests or web endpoints.
A new source requires explicit --publish. --read only uses an existing source.
"""
import argparse
import csv
import hashlib
import io
import json
import platform
import random
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns, process_time_ns
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from workbench import cloud

SEED = 20261213
METERS = 128
INTERVALS = 2048
VERSION = "meter-wh-sum-v1"


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def readings():
    """The independent reference sums each meter before flattening to CSV."""
    rng = random.Random(SEED)
    columns = [[rng.randrange(1, 501) for _ in range(INTERVALS)] for _ in range(METERS)]
    expected = {f"M{i:03}": sum(values) for i, values in enumerate(columns)}
    data = "".join(f"M{i:03},{wh}\n" for row in zip(*columns) for i, wh in enumerate(row))
    return data.encode(), expected


def aggregate(data, events):
    events.append("sum_wh")
    totals = {}
    for meter, wh in csv.reader(io.StringIO(data.decode("ascii"))):
        totals[meter] = totals.get(meter, 0) + int(wh)
    return totals


def rank(totals, k):
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))[:k]


def publish(services, source, data, expected):
    rid = "req-" + source
    try:
        services.index.lookup(rid)
    except cloud.CloudError as exc:
        if exc.status != 404:
            raise
    else:
        raise ValueError("Source already exists. Reuse it with --read.")
    start = perf_counter_ns()
    status = {"request_id": rid, "state": "running", "updated_at": utc(),
              "input_sha256": digest(data), "algorithm": VERSION}
    services.record(status)
    try:
        cached = services.cache.read(rid) == status
        events = []
        totals = aggregate(data, events)
        raw = encode(totals)
        if totals != expected or len(raw) >= 10000:
            raise ValueError("Invalid totals or oversized object")
        receipt = services.artifacts.archive(source, raw)
        services.index.attach(rid, source, receipt)
        services.record({**status, "state": "finished", "updated_at": utc(),
                         "outputs": {"artifacts": {"meter_totals_wh": source}}})
    except Exception:
        services.record({**status, "state": "failed", "updated_at": utc()})
        raise
    return {"events": events, "receipt": receipt, "redis_running": cached,
            "redis_cleared": services.cache.read(rid) is None,
            "wall_ms": (perf_counter_ns() - start) / 1e6}


def candidate(services, source, fingerprint, version):
    try:
        status, archived = services.index.lookup("req-" + source)
    except cloud.CloudError as exc:
        if exc.status == 404:
            return None, "missing_index"
        raise
    if status["state"] != "finished":
        return None, "unfinished"
    if status["input_sha256"] != fingerprint:
        return None, "input_changed"
    if status["algorithm"] != version:
        return None, "version_changed"
    if status["outputs"]["artifacts"].get("meter_totals_wh") != source or source not in archived:
        return None, "missing_receipt"
    # ArtifactStore verifies the object length and SHA-256 before returning bytes.
    return json.loads(services.artifacts.read(source, archived[source])), "verified_obs"


def measure(services, source, data, k, version, force):
    events = []
    start = perf_counter_ns()
    cpu = process_time_ns()
    fingerprint = digest(data)
    totals = None
    if force:
        reason = "forced"
    else:
        totals, reason = candidate(services, source, fingerprint, version)
    if totals is None:
        totals = aggregate(data, events)
    top = rank(totals, k)
    encoded = encode(top)
    cpu_ms = (process_time_ns() - cpu) / 1e6
    wall_ms = (perf_counter_ns() - start) / 1e6
    return {"wall_ms": wall_ms, "cpu_ms": cpu_ms, "events": events, "reason": reason,
            "input_sha256": fingerprint, "totals_sha256": digest(encode(totals)),
            "top_sha256": digest(encoded), "top": top,
            "source_id": source if reason == "verified_obs" else None}, totals


def compare(services, source, data, expected):
    # Change a single reading enough to affect both the total and the ranking.
    first, rest = data.split(b"\n", 1)
    changed = b"M000,1000000\n" + rest
    changed_expected = expected.copy()
    changed_expected["M000"] += 1000000 - int(first.split(b",")[1])
    rows = []
    for name, k, version, force, expected_reason, repeats in [
        ("replay", 5, VERSION, False, "verified_obs", 8),
        ("rerank", 10, VERSION, False, "verified_obs", 8),
        ("new_input", 5, VERSION, False, "input_changed", 1),
        ("new_version", 5, "meter-wh-sum-v2", False, "version_changed", 1),
        ("force", 5, VERSION, True, "forced", 1),
    ]:
        sample, truth = (changed, changed_expected) if name == "new_input" else (data, expected)
        for i in range(repeats):
            order = ["full", "policy"] if i % 2 == 0 else ["policy", "full"]
            pair = {"scenario": name, "trial": i + 1, "k": k, "version": version, "order": order}
            for arm in order:
                result, totals = measure(services, source, sample, k, version, arm == "full" or force)
                result["reference_match"] = totals == truth
                pair[arm] = result
            full, policy = pair["full"], pair["policy"]
            pair["ok"] = (full["reference_match"] and policy["reference_match"]
                          and full["top"] == policy["top"] and full["events"] == ["sum_wh"]
                          and policy["reason"] == expected_reason
                          and policy["events"] == ([] if expected_reason == "verified_obs" else ["sum_wh"]))
            rows.append(pair)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--publish", type=UUID, help="new UUID, writes one object and an isolated RDS row")
    mode.add_argument("--read", type=UUID, help="previous UUID, no new data objects or progress records")
    args = parser.parse_args()
    source = str(args.publish or args.read)
    data, expected = readings()
    report = {"started": utc(), "python": platform.python_version(), "system": platform.system(),
              "script_sha256": digest(Path(__file__).read_bytes()),
              "adapter_sha256": digest(Path(cloud.__file__).read_bytes()),
              "seed": SEED, "meters": METERS, "intervals": INTERVALS, "source_id": source,
              "input_bytes": len(data), "input_sha256": digest(data)}
    services = cloud.from_environment()
    if not services:
        raise RuntimeError("Missing contest cloud configuration")
    with closing(services):
        if not services.artifacts or not services.cache:
            raise RuntimeError("Both OBS and Redis must be configured")
        # Keep the configured OBS prefix. Scope the index and cache to this
        # benchmark so the workbench never lists these rows as research runs.
        namespace = services.index.project + "-meter-" + source
        services.index.project = namespace
        services.cache = cloud.ProgressCache(services.cache.client, namespace)
        if args.publish:
            report["publish"] = publish(services, source, data, expected)
        report["pairs"] = compare(services, source, data, expected)
    report["ended"] = utc()
    print(json.dumps(report, indent=2))
    if not all(row["ok"] for row in report["pairs"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
