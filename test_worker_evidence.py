"""临时取证：worker 是否能活着跑到第 9 批之后（用 poll 判活，不依赖 returncode 语义）。"""

import subprocess
import sys
import time


def test_worker_alive_past_batch9():
    p = subprocess.Popen(
        [sys.executable, "worker.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(12)
    alive_before_terminate = p.poll() is None  # True = 没自己崩
    p.terminate()
    out, err = p.communicate(timeout=5)
    assert alive_before_terminate, (
        f"worker 自己退出了 rc={p.returncode}\n--- OUT ---\n{out}\n--- ERR ---\n{err}"
    )
    assert "[批次 9] 数据非法" in err
    assert "[批次 10] 处理中" in out or "[批次 11] 处理中" in out
