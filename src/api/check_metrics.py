#!/usr/bin/env python3
"""Simple health/metrics tester for the sample Flask app.

Usage:
  python check_metrics.py --host localhost --port 8000

This script calls /ping and /metrics, prints basic summaries, and writes metrics to
`metrics.txt` in the current directory.
"""
import argparse
import sys
import requests


def check_ping(host: str, port: int):
    url = f"http://{host}:{port}/ping"
    try:
        r = requests.get(url, timeout=5)
        return r.status_code, r.text.strip()
    except Exception as e:
        return None, str(e)


def fetch_metrics(host: str, port: int):
    url = f"http://{host}:{port}/metrics"
    try:
        r = requests.get(url, timeout=10)
        # metrics are plain-text
        text = r.text
        lines = [l for l in text.splitlines() if l and not l.startswith('#')]
        return r.status_code, text, len(lines)
    except Exception as e:
        return None, str(e), 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="localhost")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args()

    print(f"Checking sample app at http://{args.host}:{args.port}")

    status, body = check_ping(args.host, args.port)
    if status is None:
        print(f"/ping request failed: {body}")
    else:
        print(f"/ping -> {status}: {body}")

    status, metrics_text, metric_count = fetch_metrics(args.host, args.port)
    if status is None:
        print(f"/metrics request failed: {metrics_text}")
        sys.exit(1)

    print(f"/metrics -> {status}, {metric_count} metric lines (non-comment)")
    # print a short preview
    preview = "\n".join(metrics_text.splitlines()[:30])
    print("--- metrics preview ---")
    print(preview)
    print("--- end preview ---")

    # save to file
    with open("metrics.txt", "w", encoding="utf-8") as fh:
        fh.write(metrics_text)
    print("Saved full metrics to metrics.txt")


if __name__ == "__main__":
    main()
