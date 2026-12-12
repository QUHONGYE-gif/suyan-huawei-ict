#!/usr/local/bin/python
"""Run shared RFdiffusion with personal outputs and a writable schedule cache."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    release = Path("/opt/ai4s/rfdiffusion/current").resolve(strict=True)
    source = release / "source/RFdiffusion"
    command = [str(release / "venv/bin/python"), str(source / "scripts/run_inference.py")]
    arguments = sys.argv[1:]
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", DGLBACKEND="pytorch")
    environment.setdefault("OMP_NUM_THREADS", "1")
    environment.setdefault("MKL_NUM_THREADS", "1")
    environment["PYTHONPATH"] = str(source) + os.pathsep + environment.get("PYTHONPATH", "")
    if any(flag in arguments for flag in ("--help", "-h", "--cfg", "--info")):
        return subprocess.call(command + arguments, env=environment)

    overrides = dict(arg.lstrip("+").split("=", 1) for arg in arguments if "=" in arg)
    started = datetime.now(timezone.utc)
    prefix = overrides.get("inference.output_prefix")
    if prefix:
        prefix = Path(prefix.strip("\"'")).expanduser().resolve()
    else:
        prefix = Path.home() / "runs" / started.strftime("rfdiffusion-%Y%m%dT%H%M%S.%fZ") / "design"
    output = prefix.parent
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"Choose an empty output directory: {output}")
    output.mkdir(parents=True, exist_ok=True, mode=0o700)

    cache = Path.home() / ".cache/ai4s/rfdiffusion" / release.name
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    for schedule in (release / "schedules").glob("*.pkl"):
        target = cache / schedule.name
        if not target.exists():
            shutil.copyfile(schedule, target)
    defaults = {
        "inference.model_directory_path": str(release / "models"),
        "inference.schedule_directory_path": str(cache),
        "hydra.run.dir": str(output / "hydra"),
        "hydra.job.chdir": "False",
    }
    for key, value in defaults.items():
        if key not in overrides:
            arguments.append(f"{key}={json.dumps(value)}" if key != "hydra.job.chdir" else f"{key}={value}")
    arguments.append("inference.output_prefix=" + json.dumps(str(prefix)))
    manifest = json.loads((release / "manifest.json").read_text())
    record = {
        "tool": "rfdiffusion", "release": release.name,
        "source_commit": manifest["source_commit"],
        "release_weights_sha256": manifest["weights_sha256"],
        "started_at": started.isoformat(), "cwd": str(Path.cwd()),
        "command": command + arguments, "output": str(output), "status": "running",
    }
    input_pdb = overrides.get("inference.input_pdb")
    if input_pdb and input_pdb not in ("null", "None"):
        path = Path(input_pdb.strip("\"'")).expanduser().resolve()
        with path.open("rb") as stream:
            record["input_pdb"] = {"path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
    record_path = output / "run.json"

    def save():
        record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

    save()
    print(f"RFdiffusion output: {output}", flush=True)
    try:
        with (output / "run.log").open("w") as log:
            with subprocess.Popen(command + arguments, env=environment, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, bufsize=1) as process:
                for line in process.stdout:
                    log.write(line)
                    log.flush()
                    print(line, end="", flush=True)
                code = process.wait()
        record["exit_code"] = code
        records = sorted(output.glob(prefix.name + "_*.trb"))
        record["metadata_files"] = [path.name for path in records]
        complete = code == 0 and bool(records) and all(path.with_suffix(".pdb").is_file() for path in records)
        record["status"] = "completed" if complete else "failed"
        return 0 if complete else (code or 1)
    except BaseException:
        record["status"] = "interrupted_or_failed"
        raise
    finally:
        record["finished_at"] = datetime.now(timezone.utc).isoformat()
        save()


if __name__ == "__main__":
    raise SystemExit(main())
