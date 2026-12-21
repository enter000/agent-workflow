#!/usr/bin/env python3
"""How many more items of a series this computer has room for now.

python3 lanes.py '<check command>' [<seconds the same command took before the series>], from the project's folder.
Runs the check command once and compares the memory and processor it takes with half of what is free: the other half
stays for the person at the computer. An item counts as two checks: it also runs a dev server and a browser. No room
when the check runs much slower than before the series or macOS slows an overheated processor down.
"""
import os
import re
import resource
import subprocess
import sys
import tempfile
import time

MOST_TRIED = 3
SHARE_FOR_SERIES = 0.5
ITEM_TO_CHECK_MEMORY = 2
CHOKING = 1.5
THROTTLED = 80
GB = 1024**3


def sysctl(name):
    return int(subprocess.check_output(["sysctl", "-n", name]))


def free_memory():
    if sys.platform == "darwin":
        return sysctl("hw.memsize") * sysctl("kern.memorystatus_level") // 100
    with open("/proc/meminfo") as meminfo:
        return next(int(line.split()[1]) * 1024 for line in meminfo if line.startswith("MemAvailable"))


def processor_speed():
    if sys.platform != "darwin":
        return 100
    limit = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", subprocess.check_output(["pmset", "-g", "therm"], text=True))
    return int(limit.group(1)) if limit else 100


def tree_memory(root):
    children, memory = {}, {}
    for line in subprocess.check_output(["ps", "-Ao", "pid=,ppid=,rss="], text=True).splitlines():
        pid, parent, kilobytes = map(int, line.split())
        children.setdefault(parent, []).append(pid)
        memory[pid] = kilobytes * 1024
    total, queue = 0, [root]
    while queue:
        pid = queue.pop()
        total += memory.get(pid, 0)
        queue += children.get(pid, [])
    return total


def measure(command):
    with tempfile.TemporaryFile("w+") as log:
        started, before = time.time(), resource.getrusage(resource.RUSAGE_CHILDREN)
        check = subprocess.Popen(command, shell=True, stdout=log, stderr=subprocess.STDOUT)
        peak, speed = 0, 100
        while check.poll() is None:
            peak = max(peak, tree_memory(check.pid))
            speed = min(speed, processor_speed())
            time.sleep(0.3)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        log.seek(0)
        output = log.read()
    seconds = time.time() - started
    processor = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    return check.returncode, output, seconds, peak, processor / seconds, speed


def room(memory, cores, check_memory, check_cores, slowdown=1, speed=100):
    if slowdown > CHOKING or speed < THROTTLED:
        return 0
    by_memory = int(memory * SHARE_FOR_SERIES / max(check_memory * ITEM_TO_CHECK_MEMORY, 1))
    by_cores = int(cores * SHARE_FOR_SERIES / max(check_cores, 1))
    return min(MOST_TRIED, by_memory, by_cores)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit("usage: lanes.py '<check command>' [<seconds it took before the series>]")
    memory, cores = free_memory(), max(0, os.cpu_count() - os.getloadavg()[0])
    code, output, seconds, check_memory, check_cores, speed = measure(sys.argv[1])
    if code:
        print("\n".join(output.splitlines()[-20:]))
        sys.exit(f"Room: 0 (not measured: the check command failed with code {code})")
    slowdown = seconds / float(sys.argv[2]) if len(sys.argv) == 3 else 1
    print(
        f"Room: {room(memory, cores, check_memory, check_cores, slowdown, speed)} "
        f"(free: {memory / GB:.1f} GB, {cores:.0f} cores; the check: {seconds:.0f} s, x{slowdown:.1f} of its time "
        f"before the series, {check_memory / GB:.1f} GB, {check_cores:.1f} cores; processor at {speed}% of its speed)"
    )


if __name__ == "__main__":
    main()
