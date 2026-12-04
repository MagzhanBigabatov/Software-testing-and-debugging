# AI Appendix — SIS 4
## 1. AI Tools Used

**Student Assignment:** SIS 4 
**Course:** Software Testing and Debugging, KBTU  
**AI Tool Used:** Claude Opus 5.5

## 2. Prompts Used

I need to complete "Simple performance test". The full brief is attached. Do the whole task by this requirements:

1. Target: practice target.py (ThreadingHTTPServer + Semaphore) and change it: raise WORKERS to 8, give endpoints different work times (GET /items 50 ms, GET /items/<id> 20 ms, add a deliberately slow GET /search 200 ms), all sharing one worker pool. It must listen only on 127.0.0.1 — never test any system I don't own.

2. Workload model: a Locust locustfile.py with a 60/30/10 mix (/items, /items/[id] with random ids, /search), think time between(0.5, 1.5), name= grouping. State that the mix is assumed because there is no analytics.

3. Before running anything, write PREDICTION.md using Little's Law: mean service time for the mix, theoretical capacity (WORKERS / S), per-user rate, users at the knee, predicted throughput and p50/p95 per load level, and the expected gap to theory with reasons. Do not edit it after the runs.

4. Make the test reproducible: a Python virtual env with requirements.txt (pinned locust version), a script that starts the target, runs Locust headless at 50/100/150/200/300 users (spawn rate = users/5, 120 s each, --reset-stats, --csv per level), records machine, OS, Python/Locust versions, timestamps and load profile to a JSON file, and stops the target. Run a short smoke test first, then the full run. If the requirement's pass/fail boundary falls between two levels, add an extra level to locate it.

5. A script that builds the results tables straight from Locust's CSVs: aggregated and per-endpoint throughput, request count, p50/p95/p99, mean next to the percentiles, max, error rate. Never average percentiles across runs or endpoints.

6. REPORT.md in English with: target changes; workload model and its source; a performance requirement in the six-part form (N users, operation, p95, p99, error rate, duration, environment, data volume) on GET /items; full test conditions; results tables with offered load vs. throughput; reading of the numbers (where throughput stops following offered load, why aggregate p95 is misleading, Little's Law check per level); prediction vs. measurement table with an honest explanation of where the prediction was wrong and why; a conclusion with the knee and what to investigate next.

7. README.md that lets someone reproduce everything (setup, full run, manual web-UI run, one-level headless command, conditions summary), a .gitignore excluding .venv, and AI_APPENDIX.md disclosing AI use with a checklist for me to verify every reported number against the CSVs.

## 3. AI-Generated Output

- `target.py` — local HTTP server with three endpoints and a shared worker pool.
- `locustfile.py` — Locust workload model with a 60/30/10 request distribution.
- `run_load_levels.py` — automated execution of load tests at different user levels.
- `analyze.py` — automated processing of Locust CSV results.
- `PREDICTION.md` — theoretical performance prediction based on Little's Law.
- `REPORT.md` — performance testing report with measurements and analysis.
- `README.md` — project setup and execution instructions.
- `results/` — CSV files, test conditions and generated summaries.

## 4. Review and Changes

The project was reviewed against the official SIS 4 requirements and grading criteria.

The following areas were checked and adjusted:

| Component | Review / Changes |
|---|---|
| Target application | Checked endpoint implementation and shared worker pool |
| Locust workload | Checked task weights, random IDs, think time and request grouping |
| Performance prediction | Checked theoretical calculations and preservation of the pre-test prediction |
| Load test runner | Added a smoke-test step, per-level timestamps and run-condition recording |
| Results analysis | Added mean and maximum response times to endpoint tables and compared results with the original CSV data |
| REPORT.md | Improved structure, added a Little's Law check for every load level, and removed references to logs that are not part of the submission |
| README.md | Added setup, smoke-test, manual web-UI and one-level headless execution instructions |
| Python source files | Removed unnecessary comments and docstrings while retaining the required functionality |

The original performance measurements were preserved. Reported percentiles were not averaged across different load levels or endpoints.

## 5. Verification

The following checks were performed:

- Python source files were checked for syntax errors.
- The target server was started locally.
- The implemented endpoints were checked for their HTTP responses.
- Locust configuration was reviewed.
- Existing CSV results were checked against the values presented in the report.
- Throughput, p50, p95, p99 and error-rate calculations were reviewed.
- The Little's Law calculations and performance knee interpretation were examined.
- Project dependencies and execution instructions were reviewed.

The original load-test results were retained as the basis for the report. A complete new load-test execution was not performed after the final documentation and runner adjustments.

## 6. Limitations

The workload distribution is an assumed model because real user analytics are not available.

The tests were performed against a local application running on the same machine as the load generator. Therefore, the measurements may also be affected by local CPU scheduling and resource usage.

The results describe the performance of the practice application under the recorded conditions and should not be interpreted as production-system benchmarks.