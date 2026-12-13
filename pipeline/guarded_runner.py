#!/usr/bin/env python3
"""Run one local media job below-normal priority with live resource cut-offs."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from resource_guard import LIMITS, report


def main():
    parser = argparse.ArgumentParser(description="Run one below-normal-priority command and terminate it on resource-limit breach.")
    parser.add_argument("--log", required=True, help="Ignored local JSONL telemetry log")
    parser.add_argument("--interval-seconds", type=float, default=5.0)
    parser.add_argument("command", nargs=argparse.REMAINDER, help="Command after --")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("provide a command after --")
    first = report()
    if not first["safe_to_start"]:
        print(json.dumps({"status": "refused", "telemetry": first}, indent=2)); return 2
    Path(args.log).parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = str(first["machine"]["max_worker_cores"])
    env["MKL_NUM_THREADS"] = str(first["machine"]["max_worker_cores"])
    flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
    process = subprocess.Popen(command, env=env, creationflags=flags)
    with Path(args.log).open("a", encoding="utf-8") as log:
        while process.poll() is None:
            telemetry = report()
            log.write(json.dumps({"timestamp": time.time(), "pid": process.pid, "telemetry": telemetry}) + "\n"); log.flush()
            if not telemetry["safe_to_start"]:
                process.terminate()
                try: process.wait(timeout=15)
                except subprocess.TimeoutExpired: process.kill()
                print(json.dumps({"status": "terminated_for_safety", "telemetry": telemetry}, indent=2))
                return 3
            time.sleep(args.interval_seconds)
    print(json.dumps({"status": "completed", "returncode": process.returncode}, indent=2))
    return process.returncode


if __name__ == "__main__":
    sys.exit(main())
