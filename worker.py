"""worker.py — 模拟数据处理流水线（跑到第 5 批遇到脏数据会跳过并继续）"""

import time
import traceback

BATCH = 0
while True:
    BATCH += 1
    print(f"[批次 {BATCH}] 处理中...", flush=True)
    try:
        # 校验照旧：脏数据必须被识别出来（不吞错、不假装正常）
        if BATCH == 5:
            raise ValueError(f"批次 {BATCH} 数据格式非法: temp=None")
        time.sleep(1)
        print(f"[批次 {BATCH}] 完成", flush=True)
    except Exception as e:
        # 单批失败不拖垮流水线：记录日志 → 跳过该批 → 继续下一批
        print(f"[批次 {BATCH}] 跳过（坏数据）: {type(e).__name__}: {e}", flush=True)
        traceback.print_exc()
        continue
