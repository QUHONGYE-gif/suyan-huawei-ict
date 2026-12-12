#!/usr/local/bin/python
"""Run the shared ProteinMPNN release, saving outputs in the member workspace."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

RUNTIME = Path("/opt/ai4s/proteinmpnn")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    release = (RUNTIME / "current").resolve(strict=True)
    source = release / "source/ProteinMPNN"
    command = [str(release / "venv/bin/python"), str(source / "protein_mpnn_run.py")]
    arguments = sys.argv[1:]
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if "--help" in arguments or "-h" in arguments:
        return subprocess.call(command + arguments, env=environment)

    # Keep all upstream options and sampling defaults; only choose a safe output.
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--out_folder")
    parser.add_argument("--pdb_path")
    parser.add_argument("--jsonl_path")
    parser.add_argument("--path_to_fasta")
    parser.add_argument("--model_name", default="v_48_020")
    parser.add_argument("--path_to_model_weights")
    parser.add_argument("--ca_only", action="store_true")
    parser.add_argument("--use_soluble_model", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    options, _ = parser.parse_known_args(arguments)
    started = datetime.now(timezone.utc)
    output = Path(options.out_folder).expanduser() if options.out_folder else (
        Path.home() / "runs" / started.strftime("%Y%m%dT%H%M%S.%fZ")
    )
    output = output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error(f"Output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    arguments += ["--out_folder", str(output)]

    weights = source / (
        "ca_model_weights" if options.ca_only else
        "soluble_model_weights" if options.use_soluble_model else "vanilla_model_weights"
    )
    if options.path_to_model_weights:
        weights = Path(options.path_to_model_weights)
    checkpoint = weights / (options.model_name + ".pt")
    inputs = {}
    for name in ("pdb_path", "jsonl_path", "path_to_fasta"):
        value = getattr(options, name)
        if value:
            path = Path(value).resolve()
            inputs[name] = {"path": str(path), "sha256": digest(path)}
    manifest = json.loads((release / "manifest.json").read_text())
    record = {
        "release": release.name,
        "source_commit": manifest["source_commit"],
        "started_at": started.isoformat(),
        "cwd": str(Path.cwd()),
        "command": command + arguments,
        "inputs": inputs,
        "weights": {"path": str(checkpoint), "sha256": digest(checkpoint)},
        "requested_seed": options.seed,
        "output": str(output),
        "status": "running",
    }
    record_path = output / "run.json"

    def save_record():
        record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

    save_record()
    print(f"ProteinMPNN output: {output}", flush=True)
    try:
        with (output / "run.log").open("w") as log:
            with subprocess.Popen(command + arguments, env=environment,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, bufsize=1) as process:
                for line in process.stdout:
                    log.write(line)
                    log.flush()
                    print(line, end="", flush=True)
                code = process.wait()
        record["exit_code"] = code
        record["status"] = "completed" if code == 0 else "failed"
        # Seed 0 asks upstream to choose a seed; its FASTA header reports that value.
        seeds = set()
        for fasta in (output / "seqs").glob("*.fa"):
            for line in fasta.read_text().splitlines():
                match = re.search(r"(?:^|[, ])seed=(\d+)", line)
                if line.startswith(">") and match:
                    seeds.add(int(match.group(1)))
        record["effective_seeds"] = sorted(seeds)
        return code
    except BaseException:
        record["status"] = "interrupted_or_failed"
        raise
    finally:
        record["finished_at"] = datetime.now(timezone.utc).isoformat()
        save_record()


if __name__ == "__main__":
    raise SystemExit(main())
