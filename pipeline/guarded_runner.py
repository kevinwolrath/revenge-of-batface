#!/usr/bin/env python3
"""Run a local media job with optional resource telemetry."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from resource_guard import report


def main():
    parser = argparse.ArgumentParser(description="Run a command with resource telemetry.")
    parser.add_argument("--log", required=False, help="Ignored local JSONL telemetry log")
    parser.add_argument("--interval-seconds", type=float, default=5.0)
    parser.add_argument("command", nargs=argparse.REMAINDER, help="Command after --")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("provide a command after --")
    process = subprocess.Popen(command)
    if args.log:
        try:
            Path(args.log).parent.mkdir(parents=True, exist_ok=True)
            with Path(args.log).open("a", encoding="utf-8") as log:
                while process.poll() is None:
                    try:
                        telemetry = report()
                        log.write(json.dumps({"timestamp": time.time(), "pid": process.pid, "telemetry": telemetry}) + "\n")
                        log.flush()
                    except Exception as exc:
                        print(f"Optional telemetry unavailable: {exc}", file=sys.stderr)
                    try:
                        process.wait(timeout=max(0.1, args.interval_seconds))
                    except subprocess.TimeoutExpired:
                        pass
        except OSError as exc:
            print(f"Optional telemetry log unavailable: {exc}", file=sys.stderr)
    process.wait()
    print(json.dumps({"status": "completed", "returncode": process.returncode}, indent=2))
    return process.returncode


if __name__ == "__main__":
    sys.exit(main())
