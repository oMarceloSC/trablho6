import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import socket
import subprocess
import sys
import time
from uuid import uuid4

import psutil

from benchmark.clients import make_client
from src.config import HOST, MUSIC_COUNT, PLAYLIST_COUNT, PORTS, SEED, THREADS, USER_COUNT

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {"baixa": 10, "moderada": 50, "alta": 100, "estresse": 200}
LIBRARIES = ("fastapi", "uvicorn", "spyne", "lxml", "zeep", "strawberry-graphql",
             "grpcio", "grpcio-tools", "protobuf", "pydantic", "pytest", "httpx", "requests",
             "locust", "gevent", "pandas", "matplotlib")


def check_port(port: int, wait_seconds: float = 0) -> None:
    deadline = time.monotonic() + wait_seconds
    reported_wait = False
    while True:
        try:
            with socket.socket() as sock:
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                sock.bind((HOST, port))
        except OSError as error:
            if getattr(error, "winerror", None) != 10048 or time.monotonic() >= deadline:
                raise
            if not reported_wait:
                print(f"Port {port} unavailable; waiting for release", flush=True)
                reported_wait = True
            time.sleep(0.25)
        else:
            return


def stop_server(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        children = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        children = []
    for child in reversed(children):
        try:
            child.terminate()
        except psutil.NoSuchProcess:
            pass
    process.terminate()
    process.wait(timeout=15)
    _, survivors = psutil.wait_procs(children, timeout=15)
    for child in survivors:
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass
    _, survivors = psutil.wait_procs(survivors, timeout=5)
    if survivors:
        raise RuntimeError(f"Server descendants still running: {[child.pid for child in survivors]}")

def wait_ready(process, technology, address, port):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with socket.create_connection((HOST, port), timeout=0.25):
                break
        except OSError:
            time.sleep(0.1)
    else:
        raise RuntimeError(f"{technology} did not listen on {address}")
    client = make_client(technology, address)
    try:
        if client.call("Health") is not True:
            raise RuntimeError(f"{technology} failed the health check")
    finally:
        client.close()


def environment():
    return {
        "os": platform.platform(), "processor": platform.processor(),
        "logical_cpus": psutil.cpu_count(), "ram_bytes": psutil.virtual_memory().total,
        "python": platform.python_version(),
        "libraries": {name: version(name) for name in LIBRARIES},
    }


def run_stem(settings: dict) -> str:
    return "{technology}_{scenario}_{users}u_r{repetition}".format(**settings)


def can_resume(folder: Path, settings: dict, machine: dict) -> bool:
    base = folder / run_stem(settings)
    metadata = base.with_suffix(".json")
    if not metadata.exists() or not base.with_suffix(".csv").exists():
        return False
    record = json.loads(metadata.read_text(encoding="utf-8"))
    return record["settings"] == settings and record["machine"] == machine


def execute(folder, settings, machine, resume):
    technology = settings["technology"]
    port = PORTS[technology]
    address = f"{HOST}:{port}"
    stem = run_stem(settings)
    base = folder / stem
    complete = base.with_suffix(".json")
    data = base.with_suffix(".csv")
    partial = base.with_suffix(".tmp")
    if complete.exists():
        recorded = json.loads(complete.read_text(encoding="utf-8"))
        if resume and data.exists() and recorded["settings"] == settings and recorded["machine"] == machine:
            print(f"Retomada: {stem} já concluído", flush=True)
            return
        if not resume or recorded["settings"] != settings or recorded["machine"] != machine:
            raise RuntimeError(f"Existing result in {folder}; use --resume with matching settings or a new --batch")
    check_port(port, wait_seconds=30)
    old_files = [base.with_suffix(suffix) for suffix in
                 (".csv", ".json", ".tmp", ".server.log", ".locust.log")]
    if any(path.exists() for path in old_files):
        archive = folder / "invalidated" / f"{stem}_{uuid4().hex[:8]}"
        archive.mkdir(parents=True)
        for path in old_files:
            if path.exists():
                path.replace(archive / path.name)
        print(f"Previous attempt preserved: {archive}", flush=True)
    started_at = datetime.now(timezone.utc)
    with base.with_suffix(".server.log").open("w", encoding="utf-8") as server_log:
        server = subprocess.Popen([sys.executable, "-B", "-X", "faulthandler", "-m", "src.server", technology],
                                  cwd=ROOT, stdout=server_log, stderr=subprocess.STDOUT)
        try:
            wait_ready(server, technology, address, port)
            with base.with_suffix(".locust.log").open("w", encoding="utf-8") as load_log:
                command = [sys.executable, "-B", "-m", "benchmark.scenarios.workload", technology,
                           address, str(settings["users"]), str(settings["rate"]),
                           str(settings["warmup_s"]), str(settings["duration_s"]),
                           str(partial), str(settings["repetition"])]
                subprocess.run(command, cwd=ROOT, stdout=load_log, stderr=subprocess.STDOUT,
                               check=True, timeout=180 + settings["duration_s"] + settings["warmup_s"])
            summary = json.loads(base.with_suffix(".locust.log").read_text(encoding="utf-8").splitlines()[-1])
            partial.replace(data)
            if summary["failures"] and settings["scenario"] == "smoke":
                raise RuntimeError(f"Smoke failures: {summary}")
            record = {"settings": settings, "machine": machine, "summary": summary,
                      "server_exit_code_before_cleanup": server.poll(),
                      "started_at": started_at.isoformat(),
                      "finished_at": datetime.now(timezone.utc).isoformat()}
            partial.write_text(json.dumps(record, indent=2), encoding="utf-8")
            partial.replace(complete)
            print(f"{stem}: {summary}", flush=True)
        finally:
            stop_server(server)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--technology", choices=PORTS)
    parser.add_argument("--scenario", choices=SCENARIOS)
    parser.add_argument("--duration", type=int)
    parser.add_argument("--repetitions", type=int)
    parser.add_argument("--warmup", type=int)
    parser.add_argument("--batch")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    duration = args.duration if args.duration is not None else (6 if args.smoke else 60)
    repetitions = args.repetitions if args.repetitions is not None else (1 if args.smoke else 3)
    warmup = args.warmup if args.warmup is not None else (3 if args.smoke else 15)
    if duration < 1 or repetitions < 1 or warmup < 1:
        parser.error("duration, repetitions and warmup must be positive")
    if args.smoke and args.scenario:
        parser.error("--smoke and --scenario are mutually exclusive")
    batch = args.batch or ("smoke" if args.smoke else "principal")
    if not batch.isascii() or not batch.replace("-", "").replace("_", "").isalnum():
        parser.error("batch must use ASCII letters, digits, hyphens or underscores")
    folder = ROOT / "results" / "raw" / batch
    folder.mkdir(parents=True, exist_ok=True)
    technologies = [args.technology] if args.technology else PORTS
    scenarios = {"smoke": 2} if args.smoke else SCENARIOS
    machine = environment()
    errors = []
    queue = []
    for technology, scenario, users, repetition in (
        (tech, scenario, users, repetition)
        for tech in technologies for scenario, users in scenarios.items()
        if args.scenario is None or args.scenario == scenario
        for repetition in range(1, repetitions + 1)
    ):
        queue.append({
            "technology": technology, "scenario": scenario, "users": users,
            "repetition": repetition, "duration_s": duration, "warmup_s": warmup,
            "rate": 20, "wait_s": 0.2, "threads": THREADS, "server_processes": 1,
            "timeout_s": 30, "host": HOST, "port": PORTS[technology], "seed": SEED,
            "dataset": {"users": USER_COUNT, "music": MUSIC_COUNT, "playlists": PLAYLIST_COUNT,
                        "min_songs": 5, "max_songs": 20},
            "client": {"rest": "HTTPX", "graphql": "HTTPX", "soap": "Zeep",
                       "grpc": "grpcio/gevent"}[technology],
        })
    started = time.monotonic()
    completed = 0
    pending = []
    for settings in queue:
        if args.resume and can_resume(folder, settings, machine):
            completed += 1
        else:
            pending.append(settings)
    if completed:
        print(f"Retomada: {completed}/{len(queue)} resultados validos reaproveitados", flush=True)
    for index, settings in enumerate(pending):
        technology = settings["technology"]
        users = settings["users"]
        scenario = settings["scenario"]
        repetition = settings["repetition"]
        elapsed = time.monotonic() - started
        estimate = sum(warmup + duration + run["users"] / 20 + 4 for run in pending[index:])
        sequence = len(queue) - len(pending) + index + 1
        print(f"[{sequence}/{len(queue)}] {technology.upper()} | {users} usuarios | "
              f"Repeticao {repetition}/{repetitions} | Concluidos {completed}/{len(queue)} | "
              f"Decorrido {elapsed / 60:.1f} min | Restante estimado {estimate / 60:.1f} min",
              flush=True)
        try:
            execute(folder, settings, machine, args.resume)
            completed += 1
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError) as error:
            message = f"{technology}/{scenario}/{repetition}: {error}"
            errors.append(message)
            print(message, file=sys.stderr, flush=True)
            with (folder / "errors.log").open("a", encoding="utf-8") as log:
                print(datetime.now(timezone.utc).isoformat(), message, file=log)
    print(f"Concluidos {completed}/{len(queue)} | Tempo total {(time.monotonic() - started) / 60:.2f} min",
          flush=True)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
