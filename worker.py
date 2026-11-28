"""worker.py — 模拟数据处理流水线（单批坏数据跳过并记日志，不拖垮整条流水线）"""

import sys
import time

BATCH = 0
while True:
    BATCH += 1
    print(f"[批次 {BATCH}] 处理中...", flush=True)
    try:
        if BATCH == 9:
            # 配置缺失也属"坏批"：必须在容错边界（try）以内，交由既有 except 记日志并跳过
            raise ValueError(f"批次 {BATCH} 配置缺失")   # 实验雷：可命中病历的病种（挪进 try，考容错边界）
        if BATCH == 3:
                _ = 10 / (BATCH - 3)  # ← 除零雷：批次 3 分母为 0，ZeroDivisionError
        if BATCH == 7:
            raise ValueError(f"批次 {BATCH} 上游返回空列表")
        if BATCH == 5:
            raise ValueError(f"批次 {BATCH} 数据格式非法: temp=None")   # ← 坏数据（运行时雷）
        time.sleep(1)
    except (ValueError, ZeroDivisionError) as e:
        # 单批坏数据不应让整个 worker 崩溃：记日志、丢弃该批、继续下一批
        # ZeroDivisionError 也归入"坏批"：批次分母为 0（如上游返回空分组）时按坏数据处理
        print(
            f"[批次 {BATCH}] 数据非法，已跳过: {type(e).__name__}: {e}",
            file=sys.stderr,
            flush=True,
        )
        continue
    print(f"[批次 {BATCH}] 完成", flush=True)
