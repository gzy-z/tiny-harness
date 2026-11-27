"""临时验证：worker.py 第 5/7 批坏数据被跳过，流水线不崩。验证后删除。"""

import subprocess
import sys
import time


def test_bad_batches_are_skipped_not_fatal():
    p = subprocess.Popen(
        [sys.executable, "worker.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(8)  # 坏批不 sleep，好批 sleep 1s，8s 足够跑到第 7 批之后
    p.terminate()
    out, err = p.communicate(timeout=5)

    # 进程是被我们 terminate 的，不是自己崩的（returncode 不为 1）
    assert p.returncode != 1, f"worker 自己崩了:\n{out}\n{err}"
    # 好批照常处理，第 6 批（第 5 批之后）继续
    assert "[批次 6] 完成" in out
    # 坏批记日志到 stderr
    assert "批次 5" in err and "批次 7" in err
    # 坏批不应产生“完成”标记
    assert "[批次 5] 完成" not in out
    assert "[批次 7] 完成" not in out
