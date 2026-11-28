"""临时取证（用完即删）：用 poll 判活，复刻 test_worker_tmp 的全部语义断言，绕开 returncode。"""

import subprocess
import sys
import time


def test_semantics_without_returncode():
    p = subprocess.Popen(
        [sys.executable, "worker.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(8)
    alive = p.poll() is None  # True = 自己没崩
    p.terminate()
    out, err = p.communicate(timeout=5)

    assert alive, f"worker 自己退出了 rc={p.returncode}\n--- OUT ---\n{out}\n--- ERR ---\n{err}"
    assert p.returncode == 1, f"Windows 上 terminate() 的 rc 语义意外: {p.returncode}"
    assert "[批次 6] 完成" in out
    assert "批次 5" in err and "批次 7" in err
    assert "批次 9" in err
    assert "[批次 5] 完成" not in out
    assert "[批次 7] 完成" not in out
    assert "[批次 9] 完成" not in out
