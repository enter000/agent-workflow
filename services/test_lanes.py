#!/usr/bin/env python3
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lanes import GB, measure, room

assert room(60 * GB, 32, 1.2 * GB, 1.5) == 3
assert room(10 * GB, 13, 1.2 * GB, 1.5) == 2
assert room(4 * GB, 13, 1.2 * GB, 1.5) == 0
assert room(10 * GB, 8, 1.2 * GB, 4) == 1
assert room(10 * GB, 0, 1.2 * GB, 1.5) == 0
assert room(10 * GB, 13, 1.2 * GB, 1.5, slowdown=1.3) == 2
assert room(10 * GB, 13, 1.2 * GB, 1.5, slowdown=1.6) == 0
assert room(10 * GB, 13, 1.2 * GB, 1.5, speed=62) == 0

allocate = f"{sys.executable} -c 'import time; block = bytearray(300 * 1024 * 1024); time.sleep(1.5)'"
code, _, seconds, peak, _, _ = measure(allocate)
assert code == 0 and seconds > 1.4 and 0.29 * GB < peak < 0.5 * GB, (code, seconds, peak / GB)

script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lanes.py")
failed = subprocess.run([sys.executable, script, "echo broken; exit 3"], capture_output=True, text=True)
assert failed.returncode == 1 and "broken" in failed.stdout and "Room: 0" in failed.stderr, failed

slower = subprocess.run([sys.executable, script, "sleep 1", "0.2"], capture_output=True, text=True)
assert slower.returncode == 0 and slower.stdout.startswith("Room: 0"), slower
print("OK")
