#!/opt/ai4s/boltz/current/venv/bin/python
"""Run shared Boltz-2 using preloaded weights and personal output directories."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace


def redacted(arguments):
    result, hide_next = [], False
    for value in arguments:
        if hide_next:
            result.append("<redacted>")
            hide_next = False
        elif value.split("=", 1)[0] in {"--msa_server_password", "--api_key_value"}:
            result.append(value.split("=", 1)[0] + "=<redacted>" if "=" in value else value)
            hide_next = "=" not in value
        else:
            result.append(value)
    return result


def main():
    release = Path("/opt/ai4s/boltz/current").resolve(strict=True)
    command = [str(release / "venv/bin/boltz")]
    arguments = sys.argv[1:]
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", WANDB_MODE="disabled")
    environment.setdefault("OMP_NUM_THREADS", "1")
    environment.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("NUMBA_CACHE_DIR", str(Path.home() / ".cache/ai4s/boltz/numba"))
    environment["NUMBA_CACHE_DIR"] = os.environ["NUMBA_CACHE_DIR"]
    if not arguments or arguments[0] != "predict" or "--help" in arguments:
        return subprocess.call(command + arguments, env=environment)

    # Reuse Boltz's own option parser, including options placed before the input.
    from boltz.main import predict

    with predict.make_context("predict", arguments[1:]) as context:
        options = SimpleNamespace(**context.params)
        explicit_output = context.get_parameter_source("out_dir").name == "COMMANDLINE"
        explicit_cache = context.get_parameter_source("cache").name == "COMMANDLINE"
        explicit_workers = context.get_parameter_source("num_workers").name == "COMMANDLINE"
        explicit_threads = context.get_parameter_source("preprocessing_threads").name == "COMMANDLINE"
    if options.model != "boltz2":
        raise SystemExit("This shared release provides Boltz-2 weights.")
    cache = Path(options.cache).expanduser().resolve() if explicit_cache else release / "cache"
    for name in ("boltz2_conf.ckpt", "boltz2_aff.ckpt", "mols.tar", "mols"):
        if not (cache / name).exists():
            raise SystemExit(f"Preloaded model data is missing: {cache / name}")
    started = datetime.now(timezone.utc)
    output = Path(options.out_dir).expanduser() if explicit_output else (
        Path.home() / "runs" / started.strftime("boltz-%Y%m%dT%H%M%S.%fZ")
    )
    output = output.resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"Choose an empty output directory: {output}")
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    arguments += ["--out_dir", str(output), "--cache", str(cache)]
    if not explicit_workers:
        arguments += ["--num_workers", "0"]
    if not explicit_threads:
        arguments += ["--preprocessing-threads", "1"]
    # The project's CUDA 12.4 runtime conflicts with optional cuEquivariance
    # dependencies. Upstream's standard PyTorch kernels still execute on GPU.
    if "--no_kernels" not in arguments:
        arguments.append("--no_kernels")
    manifest = json.loads((release / "manifest.json").read_text())
    data = Path(options.data).expanduser().resolve()
    inputs = {}
    for path in ([data] if data.is_file() else sorted(data.iterdir())):
        if path.is_file():
            with path.open("rb") as stream:
                inputs[str(path)] = hashlib.file_digest(stream, "sha256").hexdigest()
    record = {
        "tool": "boltz2", "release": release.name, "version": manifest["version"],
        "source_commit": manifest["source_commit"],
        "release_weights_sha256": manifest["weights_sha256"], "cache": str(cache),
        "started_at": started.isoformat(),
        "cwd": str(Path.cwd()), "command": command + redacted(arguments), "inputs": inputs,
        "seed": options.seed, "no_kernels": True, "output": str(output), "status": "running",
    }
    record["checkpoint_overrides"] = {}
    for name in ("checkpoint", "affinity_checkpoint"):
        value = getattr(options, name, None)
        if value:
            path = Path(value).expanduser().resolve()
            with path.open("rb") as stream:
                record["checkpoint_overrides"][name] = {
                    "path": str(path), "sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
                }
    record_path = output / "run.json"

    def save():
        record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

    save()
    print(f"Boltz output: {output}", flush=True)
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
        structures = sorted(output.glob("boltz_results_*/predictions/*/*_model_*.cif"))
        structures += sorted(output.glob("boltz_results_*/predictions/*/*_model_*.pdb"))
        record["structures"] = [str(path.relative_to(output)) for path in structures]
        complete = code == 0 and bool(structures)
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
