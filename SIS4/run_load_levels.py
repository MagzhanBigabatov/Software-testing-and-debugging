import argparse
import csv
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
HOST = "http://127.0.0.1:8000"
DEFAULT_LEVELS = [50, 100, 125, 150, 200, 300]
SMOKE_ENDPOINTS = {"GET /items", "GET /items/[id]", "GET /search"}


def wait_for_target(process, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError("target.py stopped before it became available")
        try:
            with urllib.request.urlopen(HOST + "/items", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("target.py did not start")


def machine_info():
    info = {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "processor": platform.processor(),
        "logical_cpus": os.cpu_count(),
    }
    try:
        result = subprocess.run(
            [sys.executable, "-m", "locust", "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        info["locust"] = result.stdout.strip().split(" from ")[0]
    except (OSError, subprocess.CalledProcessError):
        info["locust"] = "unavailable"
    return info


def locust_command(users, spawn_rate, run_time, csv_prefix=None):
    command = [
        sys.executable,
        "-m",
        "locust",
        "-f",
        str(HERE / "locustfile.py"),
        "--host",
        HOST,
        "--headless",
        "--users",
        str(users),
        "--spawn-rate",
        str(spawn_rate),
        "--run-time",
        run_time,
        "--reset-stats",
        "--only-summary",
        "--loglevel",
        "WARNING",
    ]
    if csv_prefix is not None:
        command.extend(["--csv", str(csv_prefix)])
    return command


def run_smoke_test():
    smoke_users = 10
    smoke_spawn_rate = 10
    smoke_run_time = "15s"
    with tempfile.TemporaryDirectory(prefix="sis4_smoke_") as temp_dir:
        prefix = Path(temp_dir) / "smoke"
        command = locust_command(
            smoke_users, smoke_spawn_rate, smoke_run_time, prefix
        )
        subprocess.run(command, cwd=HERE, check=True)
        stats_file = Path(f"{prefix}_stats.csv")
        if not stats_file.exists():
            raise RuntimeError("Smoke test did not produce a Locust statistics CSV")
        with open(stats_file, newline="", encoding="utf-8") as file:
            rows = {row["Name"]: row for row in csv.DictReader(file)}
        missing = SMOKE_ENDPOINTS.difference(rows)
        if missing:
            raise RuntimeError(
                "Smoke test did not exercise all endpoints: " + ", ".join(sorted(missing))
            )
        total_requests = 0
        total_failures = 0
        for name in SMOKE_ENDPOINTS:
            count = int(rows[name]["Request Count"])
            failures = int(rows[name]["Failure Count"])
            if count == 0:
                raise RuntimeError(f"Smoke test recorded no requests for {name}")
            total_requests += count
            total_failures += failures
        if total_failures:
            raise RuntimeError(f"Smoke test recorded {total_failures} failed requests")
        return {
            "users": smoke_users,
            "spawn_rate": smoke_spawn_rate,
            "run_time": smoke_run_time,
            "requests": total_requests,
            "failures": total_failures,
            "endpoints_checked": sorted(SMOKE_ENDPOINTS),
            "status": "passed",
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--levels", type=int, nargs="+", default=DEFAULT_LEVELS)
    parser.add_argument(
        "--run-time",
        default="125s",
        help="total Locust run time per level, including ramp-up",
    )
    args = parser.parse_args()
    if any(level < 1 for level in args.levels):
        parser.error("all user levels must be positive integers")

    RESULTS.mkdir(exist_ok=True)
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    conditions = {
        "started": started,
        "machine": machine_info(),
        "target": "target.py, bind=127.0.0.1:8000, WORKERS=8, /items 50 ms, /items/[id] 20 ms, /search 200 ms",
        "workload": "locustfile.py, task weights 6:3:1 (60/30/10), think time uniform 0.5-1.5 s",
        "data": "no database; static JSON response body of approximately 30-40 bytes",
        "run_time_per_level": args.run_time,
        "run_time_includes_ramp_up": True,
        "levels": [],
    }
    target = None

    try:
        target = subprocess.Popen([sys.executable, str(HERE / "target.py")], cwd=HERE)
        wait_for_target(target)
        conditions["smoke_test"] = run_smoke_test()
        for users in args.levels:
            spawn_rate = max(1, users // 5)
            prefix = RESULTS / f"u{users}"
            command = locust_command(users, spawn_rate, args.run_time, prefix)
            level_started = datetime.now().astimezone().isoformat(timespec="seconds")
            started_at = time.perf_counter()
            print(
                f"\n=== {users} users, spawn rate {spawn_rate}/s, {args.run_time} total ===",
                flush=True,
            )
            subprocess.run(command, cwd=HERE, check=True)
            level_finished = datetime.now().astimezone().isoformat(timespec="seconds")
            conditions["levels"].append(
                {
                    "users": users,
                    "spawn_rate": spawn_rate,
                    "started": level_started,
                    "finished": level_finished,
                    "wall_seconds": round(time.perf_counter() - started_at, 1),
                }
            )
            time.sleep(5)
    finally:
        if target is not None and target.poll() is None:
            target.terminate()
            try:
                target.wait(timeout=5)
            except subprocess.TimeoutExpired:
                target.kill()
                target.wait()
        conditions["finished"] = datetime.now().astimezone().isoformat(timespec="seconds")
        stamp = started.replace(":", "").replace("-", "")
        (RESULTS / f"conditions_{stamp}.json").write_text(
            json.dumps(conditions, indent=2), encoding="utf-8"
        )

    print("\nDone. Run: python analyze.py")


if __name__ == "__main__":
    main()
