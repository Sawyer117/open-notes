"""Recompute the 64-request tables using the CSVs next to this script."""

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ttft_compare import compare, load  # noqa: E402


def read(case, path):
    filename = HERE / f"{case}-{path}.csv"
    rows = load(filename)
    if set(rows) != {str(i) for i in range(1, 65)}:
        raise ValueError(f"Expected requests 1..64 in {filename.name}")
    with filename.open(encoding="utf-8", newline="") as stream:
        flags = {
            r["request_id"]: int(r["identical_output"]) for r in csv.DictReader(stream)
        }
    if not set(flags.values()) <= {0, 1}:
        raise ValueError("Expected binary output identity flags")
    return rows, flags


def subset(rows, start, end):
    return {str(i): rows[str(i)] for i in range(start, end + 1)}


def main():
    print("All times in seconds. DSpark minus the same-run control.")
    print(
        "case        control requests  median_paired_TTFT   p95  median_queue    hit_delta  same_output"
    )
    for case in ("on", "off", "capacity", "budget", "manager"):
        control = "ar" if case == "manager" else "mtp"
        x, same = read(case, control)
        y, check = read(case, "dspark")
        if same != check or sum(v["prompt_tokens"] for v in x.values()) != 2119027:
            raise ValueError("Inconsistent paired panel")
        for lo, hi in ((1, 64), (1, 25), (26, 64)):
            a, b = subset(x, lo, hi), subset(y, lo, hi)
            metrics = compare(a, b)["metrics"]

            def delta(key):
                return metrics[key]["paired_candidate_minus_reference"]

            hits = sum(b[i]["cached_tokens"] - a[i]["cached_tokens"] for i in b)
            print(
                f"{case:11} {control:7} {lo:2}-{hi:<3}"
                f" {delta('ttft_ms')['p50'] / 1000:18.3f}"
                f" {delta('ttft_ms')['p95'] / 1000:7.3f}"
                f" {delta('queue_ms')['p50'] / 1000:12.3f}"
                f" {hits:12} {sum(same[i] for i in b):12}"
            )
    print("\nAPC on, budget 8192. Per-request differences.")
    print("index length DSpark_hits MTP_hits  queue  prefill   TTFT")
    x, _ = read("on", "mtp")
    y, _ = read("on", "dspark")
    for i in map(str, range(1, 65)):
        a, b = x[i], y[i]
        print(
            f"{i:>5} {a['prompt_tokens']:6} {b['cached_tokens']:11} {a['cached_tokens']:8}",
            *(
                f"{(b[k] - a[k]) / 1000:7.3f}"
                for k in ("queue_ms", "prefill_ms", "ttft_ms")
            ),
        )


if __name__ == "__main__":
    main()
