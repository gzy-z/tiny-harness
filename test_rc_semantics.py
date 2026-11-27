"""临时取证：验证 terminate() 在本平台返回的 returncode 语义。

对照：一个绝对健康、绝不会自己崩的进程，被 terminate 后 rc 是多少？
若同样是 1，则 test_worker_tmp.py 用 rc != 1 判"没崩"在本平台是假阳性。
"""

import subprocess
import sys
import time

HEALTHY = "import time\nwhile True:\n    time.sleep(0.2)\n"


def test_terminate_returncode_semantics():
    # 对照组1：健康进程 + terminate
    p1 = subprocess.Popen([sys.executable, "-c", HEALTHY])
    time.sleep(1.5)
    assert p1.poll() is None, "对照组自己就退出了，实验无效"
    p1.terminate()
    p1.wait(timeout=5)
    rc_healthy = p1.returncode

    # 对照组2：真的自己崩掉的进程（未捕获 ValueError）
    p2 = subprocess.Popen(
        [sys.executable, "-c", "raise ValueError('boom')"],
        stderr=subprocess.DEVNULL,
    )
    p2.wait(timeout=5)
    rc_crash = p2.returncode

    print(f"\n健康进程被 terminate 的 rc = {rc_healthy!r}")
    print(f"真崩溃进程的 rc         = {rc_crash!r}")
    assert rc_healthy == rc_crash, (
        "本平台 terminate() 退出码与真崩溃可区分，原测试断言有效，我的判断错误"
    )
