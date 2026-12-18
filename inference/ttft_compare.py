"""Compare matched request instances from two local CSVs. No network or row output."""

import argparse
import csv
import json
import math
from pathlib import Path

REQUIRED = ("request_id", "prompt_tokens", "output_tokens", "ttft_ms")
OPTIONAL = ("queue_ms", "prefill_ms", "cached_tokens", "tpot_ms", "preemptions")
INTS = {"prompt_tokens", "output_tokens", "cached_tokens", "preemptions"}


def load(path):
    rows = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not set(REQUIRED).issubset(fields):
            raise ValueError("Missing required column or duplicate headers")
        for record in reader:
            line = reader.line_num
            key = (record.get("request_id") or "").strip()
            if not key or key in rows or None in record or None in record.values():
                raise ValueError(
                    f"Missing or duplicate ID, or malformed row at line {line}"
                )
            item = {}
            for name in (*REQUIRED[1:], *OPTIONAL):
                raw = record.get(name, "").strip()
                if not raw and name in OPTIONAL:
                    item[name] = None
                    continue
                try:
                    number = int(raw) if name in INTS else float(raw)
                    valid = math.isfinite(number) and number >= 0
                except (ValueError, OverflowError):
                    valid = False
                if not valid:
                    raise ValueError(f"Invalid {name} at line {line}") from None
                item[name] = number
            if not item["output_tokens"]:
                raise ValueError(
                    f"No first token at line {line}. Report failures separately"
                )
            if (item["cached_tokens"] or 0) > item["prompt_tokens"]:
                raise ValueError(f"Cache count exceeds input at line {line}")
            if item["output_tokens"] == 1:
                item["tpot_ms"] = None
            rows[key] = item
    if not rows:
        raise ValueError("No observations")
    return rows


def distribution(values):
    ordered = sorted(v for v in values if v is not None)
    n = len(ordered)
    return {
        "n": n,
        "p50": ordered[math.ceil(n * 0.50) - 1] if n else None,
        "p95": ordered[math.ceil(n * 0.95) - 1] if n else None,
    }


def compare(ref, cand):
    if ref.keys() != cand.keys():
        raise ValueError("Request ID sets differ. Check failed or missing requests")
    pairs = [(a, cand[key]) for key, a in ref.items()]
    if any(a["prompt_tokens"] != b["prompt_tokens"] for a, b in pairs):
        raise ValueError("Prompt length changed for a matched request")
    report = {
        "requests": len(pairs),
        "output_length_changed": sum(
            a["output_tokens"] != b["output_tokens"] for a, b in pairs
        ),
        "percentile_method": "nearest rank",
        "metrics": {},
    }
    for name in ("ttft_ms", "output_tokens", *OPTIONAL):
        report["metrics"][name] = {
            "reference": distribution(a[name] for a, b in pairs),
            "candidate": distribution(b[name] for a, b in pairs),
            "paired_candidate_minus_reference": distribution(
                b[name] - a[name]
                for a, b in pairs
                if a[name] is not None and b[name] is not None
            ),
        }
    groups = {k: [] for k in ("more", "same", "fewer", "unknown")}
    for a, b in pairs:
        x, y = a["cached_tokens"], b["cached_tokens"]
        group = (
            "unknown"
            if None in (x, y)
            else ("more" if y > x else "fewer" if y < x else "same")
        )
        groups[group].append(b["ttft_ms"] - a["ttft_ms"])
    report["paired_ttft_ms_by_candidate_cache_hits"] = {
        k: distribution(v) for k, v in groups.items()
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("candidate")
    args = parser.parse_args()
    try:
        result = compare(load(args.reference), load(args.candidate))
    except (OSError, UnicodeError, csv.Error):
        parser.error(
            "Cannot read CSV. Check local files, UTF-8 encoding and CSV format"
        )
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
