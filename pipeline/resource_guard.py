#!/usr/bin/env python3
"""Read-only safety preflight for local animation jobs on a shared laptop."""
import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys

LIMITS = {
    "max_cpu_fraction": 0.5,
    "min_free_ram_fraction": 0.10,
    "min_free_ram_gib": 2,
    "min_free_vram_mib": 2048,
    "max_gpu_temperature_c": 80,
    "target_max_gpu_utilisation_percent": 75,
    "max_cpu_temperature_c": 85,
    "min_free_disk_gib": 30,
}


class MemoryStatus(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("memory_load", ctypes.c_ulong),
               ("total_phys", ctypes.c_ulonglong), ("avail_phys", ctypes.c_ulonglong),
               ("total_page_file", ctypes.c_ulonglong), ("avail_page_file", ctypes.c_ulonglong),
               ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong),
               ("avail_extended_virtual", ctypes.c_ulonglong)]


def memory():
    if os.name == "nt":
        status = MemoryStatus(); status.length = ctypes.sizeof(status)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total_phys, status.avail_phys
    pages = os.sysconf("SC_PHYS_PAGES"); size = os.sysconf("SC_PAGE_SIZE")
    total = pages * size
    return total, total  # non-Windows fallback cannot reliably read free memory


def gpu():
    query = "memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu"
    try:
        output = subprocess.check_output(["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"], text=True, stderr=subprocess.DEVNULL).strip().splitlines()[0]
        total, used, free, temp, utilisation = [int(x.strip()) for x in output.split(",")]
        return {"vram_total_mib": total, "vram_used_mib": used, "vram_free_mib": free, "gpu_temperature_c": temp, "gpu_utilisation_percent": utilisation}
    except (FileNotFoundError, subprocess.CalledProcessError, IndexError, ValueError):
        return None


def report():
    total, available = memory()
    disk = shutil.disk_usage(os.getcwd())
    details = {
        "logical_cores": os.cpu_count() or 1,
        "max_worker_cores": max(1, int((os.cpu_count() or 1) * LIMITS["max_cpu_fraction"])),
        "ram_total_gib": round(total / 2**30, 2),
        "ram_free_gib": round(available / 2**30, 2),
        "ram_free_fraction": round(available / total, 3),
        "disk_free_gib": round(disk.free / 2**30, 2),
        "gpu": gpu(),
    }
    failures = []
    minimum_ram = max(total * LIMITS["min_free_ram_fraction"], LIMITS["min_free_ram_gib"] * 2**30)
    if available < minimum_ram: failures.append("less than 10% system RAM or 2 GiB free")
    if details["disk_free_gib"] < LIMITS["min_free_disk_gib"]: failures.append("less than 30 GiB disk free")
    if details["gpu"]:
        if details["gpu"]["vram_free_mib"] < LIMITS["min_free_vram_mib"]: failures.append("less than 2048 MiB VRAM free")
        if details["gpu"]["gpu_temperature_c"] >= LIMITS["max_gpu_temperature_c"]: failures.append("GPU temperature at or above 80 C")
    return {"safe_to_start": not failures, "failures": failures, "limits": LIMITS, "machine": details}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("command", choices=["report", "check"]); args = parser.parse_args()
    value = report(); print(json.dumps(value, indent=2, sort_keys=True))
    if args.command == "check" and not value["safe_to_start"]: sys.exit(2)


if __name__ == "__main__": main()
