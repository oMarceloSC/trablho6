import argparse
from datetime import datetime
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from benchmark.runner import SCENARIOS
from src.config import HOST, MUSIC_COUNT, PLAYLIST_COUNT, PORTS, SEED, THREADS, USER_COUNT

COLORS = {"rest": "#0072B2", "soap": "#D55E00", "graphql": "#CC79A7", "grpc": "#009E73"}
METRICS = {
    "rps": ("Requisições por segundo", "req/s"),
    "mean_ms": ("Latência média", "ms"),
    "p95_ms": ("Média dos valores de p95 por execução", "ms"),
    "p99_ms": ("Média dos valores de p99 por execução", "ms"),
    "error_pct": ("Taxa de erros por execução", "%"),
    "mean_payload_bytes": ("Tamanho médio do payload de sucesso", "bytes"),
}
REQUIRED_OPERATIONS = {
    "ListUser", "ListMusic", "ListUserPlaylists", "ListPlaylistMusic", "ListMusicPlaylists"
}
COLUMNS = ["operation", "latency_ms", "payload_bytes", "success", "error"]
ROOT = Path(__file__).resolve().parents[1] / "results"


def read_runs(raw: Path) -> tuple[pd.DataFrame, list[dict]]:
    rows = []
    environments = []
    seen = set()
    failures_by_operation = []
    intervals = []
    principal = raw.name == "principal"
    expected = {(technology, scenario, users, repetition)
                for technology in PORTS for scenario, users in SCENARIOS.items()
                for repetition in range(1, 4)}
    for metadata in sorted(raw.glob("*.json")):
        record = json.loads(metadata.read_text(encoding="utf-8"))
        settings = record["settings"]
        key = tuple(settings[name] for name in ("technology", "scenario", "users", "repetition"))
        technology, scenario, users, repetition = key
        if key in seen or metadata.stem != f"{technology}_{scenario}_{users}u_r{repetition}":
            raise ValueError(f"Duplicate or inconsistent run: {metadata}")
        seen.add(key)
        if principal:
            common = {
                "duration_s": 60, "warmup_s": 15, "rate": 20, "wait_s": 0.2,
                "threads": THREADS, "server_processes": 1, "timeout_s": 30,
                "host": HOST, "port": PORTS[technology], "seed": SEED,
                "dataset": {"users": USER_COUNT, "music": MUSIC_COUNT, "playlists": PLAYLIST_COUNT,
                            "min_songs": 5, "max_songs": 20},
                "client": {"rest": "HTTPX", "graphql": "HTTPX", "soap": "Zeep",
                           "grpc": "grpcio/gevent"}[technology],
            }
            if key not in expected or any(settings.get(name) != value for name, value in common.items()):
                raise ValueError(f"Unexpected experimental settings: {metadata}")
            start, finish = [datetime.fromisoformat(record[name]) for name in ("started_at", "finished_at")]
            if (finish - start).total_seconds() < settings["warmup_s"] + settings["duration_s"]:
                raise ValueError(f"Run shorter than planned: {metadata}")
            intervals.append((start, finish))
        environments.append(record["machine"])
        samples = pd.read_csv(metadata.with_suffix(".csv"))
        if (list(samples.columns) != COLUMNS or samples.empty or
                set(samples["operation"]) != REQUIRED_OPERATIONS or
                not pd.api.types.is_bool_dtype(samples["success"]) or
                not pd.api.types.is_integer_dtype(samples["payload_bytes"]) or
                not samples["payload_bytes"].ge(0).all() or
                not samples["latency_ms"].between(0, float("inf"), inclusive="left").all()):
            raise ValueError(f"Invalid request samples: {metadata}")
        if not samples["success"].eq(samples["error"].isna()).all():
            raise ValueError(f"Invalid failure details: {metadata}")
        total = len(samples)
        successful = samples.loc[samples["success"]]
        failures = total - len(successful)
        if total != record["summary"]["requests"] or failures != record["summary"]["failures"]:
            raise ValueError(f"Inconsistent samples: {metadata}")
        if failures:
            counts = samples.loc[~samples["success"]].groupby(["operation", "error"]).size()
            for (operation, error), count in counts.items():
                failures_by_operation.append((technology, scenario, users, repetition, operation, error, count))
        latency = samples["latency_ms"]
        rows.append({
            **{key: settings[key] for key in ("technology", "scenario", "users", "repetition", "duration_s")},
            "total": total, "successes": len(successful), "failures": failures,
            "error_pct": failures * 100 / total, "rps": total / settings["duration_s"],
            "success_rps": len(successful) / settings["duration_s"],
            "mean_ms": latency.mean(), "min_ms": latency.min(), "max_ms": latency.max(),
            "median_ms": latency.median(), "p95_ms": latency.quantile(0.95),
            "p99_ms": latency.quantile(0.99), "std_ms": latency.std(ddof=0),
            "mean_payload_bytes": successful["payload_bytes"].mean(),
        })
    if not rows:
        raise ValueError(f"No completed runs in {raw}")
    if any(machine != environments[0] for machine in environments):
        raise ValueError("Runs come from different experimental environments")
    if principal and seen != expected:
        raise ValueError(f"Campaign must contain 48 planned runs. Missing: {sorted(expected - seen)}")
    if {path.stem for path in raw.glob("*.csv")} != {path.stem for path in raw.glob("*.json")}:
        raise ValueError(f"Unpaired raw data or metadata in {raw}")
    intervals.sort()
    if any(finish > later_start for (_, finish), (later_start, _) in zip(intervals, intervals[1:])):
        raise ValueError("Experimental runs overlap")
    if intervals:
        elapsed = (intervals[-1][1] - intervals[0][0]).total_seconds()
        print(f"Validated: {len(rows)} runs | {sum(row['total'] for row in rows)} requests | "
              f"{sum(row['failures'] for row in rows)} failures | {elapsed / 60:.2f} min")
    failures = pd.DataFrame(failures_by_operation, columns=[
        "technology", "scenario", "users", "repetition", "operation", "error", "count",
    ])
    return pd.DataFrame(rows), failures


def draw(frame, target: Path, smoke: bool):
    title_suffix = " · Smoke test" if smoke else ""
    levels = sorted(frame["users"].unique())
    for metric, (title, unit) in METRICS.items():
        figure, axis = plt.subplots(figsize=(9, 5), layout="constrained")
        summary = frame.groupby(["technology", "users"])[metric].agg(["mean", "std"]).reset_index()
        for index, (technology, group) in enumerate(summary.groupby("technology")):
            offset = (index - 1.5) * 0.10
            positions = [levels.index(value) + offset for value in group["users"]]
            axis.errorbar(positions, group["mean"], yerr=group["std"].fillna(0),
                          marker="o", linestyle="none", capsize=4, label=technology.upper(),
                          color=COLORS[technology])
        save(figure, axis, frame, target / f"{metric}.png", title + title_suffix, unit,
             ticks=range(len(levels)))

    figure, axis = plt.subplots(figsize=(9, 5), layout="constrained")
    for technology, group in frame.groupby("technology"):
        scaling = group.groupby("users")["rps"].mean()
        axis.plot(scaling.index, scaling, marker="o", label=technology.upper(),
                  color=COLORS[technology])
    save(figure, axis, frame, target / "escalabilidade.png",
         "Vazão conforme o aumento da carga" + title_suffix, "req/s")

    figure, axis = plt.subplots(figsize=(9, 5), layout="constrained")
    users = sorted(frame["users"].unique())
    for index, (technology, group) in enumerate(frame.groupby("technology")):
        positions = [users.index(value) + (index - 1.5) * 0.12 for value in group["users"]]
        axis.scatter(positions, group["rps"], label=technology.upper(), color=COLORS[technology], alpha=0.75)
    save(figure, axis, frame, target / "variabilidade.png",
         "Vazão por repetição" + title_suffix, "req/s", ticks=range(len(users)))


def save(figure, axis, frame, path: Path, title: str, unit: str, ticks=None):
    labels = sorted(frame["users"].unique())
    axis.set_xticks(labels if ticks is None else ticks, labels)
    axis.set(xlabel="Usuários simultâneos", ylabel=unit, title=title)
    axis.grid(axis="y", alpha=0.25)
    axis.legend()
    figure.savefig(path, dpi=180)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="principal")
    args = parser.parse_args()
    if not args.batch.isascii() or not args.batch.replace("-", "").replace("_", "").isalnum():
        parser.error("invalid batch")
    frame, failures = read_runs(ROOT / "raw" / args.batch)
    tables = ROOT / "tables" / args.batch
    charts = ROOT / "charts" / args.batch
    tables.mkdir(parents=True, exist_ok=True)
    charts.mkdir(parents=True, exist_ok=True)
    frame.to_csv(tables / "execucoes.csv", index=False)
    metrics = list(frame.columns[5:])
    grouped = frame.groupby(["technology", "scenario", "users"])
    summary = grouped[metrics].agg(["mean", "std"])
    summary.columns = [f"{metric}_{stat}_per_run" for metric, stat in summary.columns]
    summary.insert(0, "runs", grouped.size())
    summary.insert(1, "requests_total", grouped["total"].sum())
    summary.insert(2, "failures_total", grouped["failures"].sum())
    if not failures.empty:
        failures.to_csv(tables / "falhas.csv", index=False)
    summary.to_csv(tables / "consolidado.csv")
    draw(frame, charts, smoke=set(frame["scenario"]) == {"smoke"})


if __name__ == "__main__":
    main()
