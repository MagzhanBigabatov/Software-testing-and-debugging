import csv
import re
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"


def load(path):
    with open(path, newline="", encoding="utf-8") as file:
        return {row["Name"]: row for row in csv.DictReader(file)}


def format_ms(value):
    return f"{float(value):.0f}"


def error_rate(row):
    request_count = int(row["Request Count"])
    failures = int(row["Failure Count"])
    return 100 * failures / max(request_count, 1)


def main():
    files = sorted(
        RESULTS.glob("u*_stats.csv"),
        key=lambda path: int(re.match(r"u(\d+)_", path.name).group(1)),
    )
    if not files:
        raise FileNotFoundError("No Locust statistics files were found in results/")

    runs = [(int(re.match(r"u(\d+)_", path.name).group(1)), load(path)) for path in files]
    output = []

    output.append("### Aggregated (all endpoints)\n")
    output.append(
        "| Users | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Max (ms) | Error rate |"
    )
    output.append("|---|---|---|---|---|---|---|---|---|")
    for users, rows in runs:
        row = rows["Aggregated"]
        output.append(
            f"| {users} | {int(row['Request Count'])} | {float(row['Requests/s']):.1f} | {row['50%']} "
            f"| {row['95%']} | {row['99%']} | {format_ms(row['Average Response Time'])} "
            f"| {format_ms(row['Max Response Time'])} | {error_rate(row):.2f} % |"
        )

    for name in ["GET /items", "GET /items/[id]", "GET /search"]:
        output.append(f"\n### {name}\n")
        output.append(
            "| Users | Requests | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Max (ms) | Error rate |"
        )
        output.append("|---|---|---|---|---|---|---|---|---|")
        for users, rows in runs:
            row = rows.get(name)
            if row is None:
                continue
            output.append(
                f"| {users} | {int(row['Request Count'])} | {float(row['Requests/s']):.1f} | {row['50%']} "
                f"| {row['95%']} | {row['99%']} | {format_ms(row['Average Response Time'])} "
                f"| {format_ms(row['Max Response Time'])} | {error_rate(row):.2f} % |"
            )

    summary = "\n".join(output) + "\n"
    (RESULTS / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
