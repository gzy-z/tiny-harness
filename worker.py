"""worker.py — 模拟数据处理流水线（监督模式的猎物：跑到第 5 批崩）"""

import time

BATCH = 0
while True:
    BATCH += 1
    print(f"[批次 {BATCH}] 处理中...", flush=True)
    if BATCH == 5:
        raise ValueError(f"批次 {BATCH} 数据格式非法: temp=None")   # ← 运行时雷
    time.sleep(1)
    print(f"[批次 {BATCH}] 完成", flush=True)
