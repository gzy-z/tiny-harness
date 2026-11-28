"""临时取证：把 worker 前 12 秒的完整 stdout/stderr 落盘，供人工核对。"""

import subprocess
import sys
import time


def test_dump_worker_output():
    p = subprocess.Popen(
        [sys.executable, "worker.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(12)
    alive = p.poll() is None
    p.terminate()
    out, err = p.communicate(timeout=5)
    with open("_probe_out.txt", "w", encoding="utf-8") as f:
        f.write(f"ALIVE_AT_12S = {alive}\nrc = {p.returncode!r}\n")
        f.write(f"--- STDOUT ---\n{out}\n--- STDERR ---\n{err}\n")
    assert alive
