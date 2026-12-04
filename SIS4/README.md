# SIS 4 — Simple Performance Test

Software Testing and Debugging · KBTU 2026

## Project Objective

This project uses Locust to test a small HTTP server running locally on `127.0.0.1`. The test measures throughput and response-time percentiles at different numbers of virtual users. The full report is available in REPORT.md.

## Project Files

| File | Description |
|---|---|
| `target.py` | Local server with 8 shared worker slots and three endpoints |
| `locustfile.py` | Workload model: 60% list, 30% item details, 10% search |
| `run_load_levels.py` | Runs a smoke test, then Locust at the selected load levels |
| `analyze.py` | Reads Locust CSV files and creates `results/summary.md` |
| `PREDICTION.md` | Prediction prepared before the original full load test |
| `REPORT.md` | Performance testing report and analysis |
| `AI_APPENDIX.md` | AI-use disclosure and review notes |
| `results/` | Raw Locust statistics, history files, run conditions, and summary |

## Setup

Python 3.10 or newer is required.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the Full Test

```bash
python run_load_levels.py
python analyze.py
```

The runner starts the local target, performs a 15-second smoke test at 10 users, verifies that all three endpoints return successful requests, and then runs the full test at **50, 100, 125, 150, 200, and 300 users**. Each full level runs for 125 seconds in total, including ramp-up. With the configured spawn rates, this leaves approximately 120 seconds after ramp-up. The target is stopped when the runner finishes or encounters an error.

To run selected levels:

```bash
python run_load_levels.py --levels 20 50 100
```

To run one level through the automation script (the smoke test is still performed first):

```bash
python run_load_levels.py --levels 100
```

To change the total run time for each full level:

```bash
python run_load_levels.py --run-time 180s
```

A new run replaces the CSV files for the same user levels in `results/`. Back up the existing results first if you need to keep them.

## Run Locust Manually

Start the server in the first terminal:

```bash
python target.py
```

Start Locust in the second terminal:

```bash
locust -f locustfile.py --host http://127.0.0.1:8000
```

Then open `http://localhost:8089` in a browser.

## Run One Headless Level Manually

With the target server already running in the first terminal, execute this in the second terminal:

```bash
locust -f locustfile.py --host http://127.0.0.1:8000 --headless --users 100 --spawn-rate 20 --run-time 125s --reset-stats --csv results/manual_u100
```

This writes the Locust CSV files with the `manual_u100` prefix. It does not overwrite the saved `u100_*` results.

## Results and Conditions

Locust writes the raw statistics to `results/`. Run `python analyze.py` to regenerate `results/summary.md`. The summary contains aggregated and per-endpoint request counts, throughput, p50, p95, p99, mean response time, maximum response time, and error rate.

Each automated run also creates a `conditions_*.json` file. It records the operating system, Python and Locust versions, processor information, target configuration, workload, smoke-test result, load levels, spawn rates, timestamps, and wall-clock durations. The run duration includes ramp-up; the original recorded tests used 120 seconds total, while the current runner defaults to 125 seconds to allow approximately 120 seconds after ramp-up.

## Safety

The target server binds to `127.0.0.1` and is intended for local practice only. Do not point the load test at a public website, an employer's system, or any other service without explicit permission.
