# 病例 BC11281823：ValueError

## 处方（复诊只读这段）
把写在 try 体外、导致容错边界漏出口的 `raise`（批次 9 配置缺失）原样整行缩进一级挪进既有 try，复用原有 except 分支记日志并跳过该批。

## 症状（报错栈末段）
```
ValueError: 批次 9 配置缺失

```

## 涉及程序
worker.py

## 根因与修法（完整复盘，供人深读）
## 取证与定位

`worker.py` 是一个「单批坏数据只跳过、不拖垮流水线」的模拟流水线，容错边界是第 10 行的 `try`：

- 边界**内**的雷：批次 3 除零、批次 5 数据格式非法、批次 7 上游空列表 —— 都走 `except (ValueError, ZeroDivisionError)`，记 stderr 日志 + `continue`，正常跳过。
- 边界**外**的雷：批次 9 的 `raise ValueError(f"批次 {BATCH} 配置缺失")` 写在 `try` 之前（第 9~10 行），完全落在保护范围之外，于是第 9 批一到，`ValueError` 直冲 `while` 循环外部、无人捕获，整个进程崩掉 —— 与报错栈 `ValueError: 批次 9 配置缺失` 完全吻合。

这就是病历里记载的**容错边界漏出口**病型：`raise` 落在 try 体外，等于给自己开了个天窗。注意批次 9 的坏数据本身是合法的（配置缺失同样是「该批不可处理」），所以正确处置是**纳入既有容错边界**，而不是删掉那行 raise 假装数据完好。

## 最小修改

一处改动，零新增状态、零新增异常类：把批次 9 的 `raise` 整行（原样保留，不删）连同一条注释，缩进一级挪进 `try` 体内，复用已有的 `except (ValueError, ZeroDivisionError)` 分支，与批次 5、7 同等待遇：记 `[批次 9] 数据非法，已跳过: ValueError: 批次 9 配置缺失` 到 stderr，`continue` 到批次 10。

改动前后对比（结构）：

```python
# 改前 —— raise 在 try 外，天窗
if BATCH == 9:
    raise ValueError(f"批次 {BATCH} 配置缺失")
try:
    if BATCH == 3: ...

# 改后 —— raise 在 try 内，受既有 except 保护
try:
    if BATCH == 9:
        # 配置缺失也属"坏批"：必须在容错边界（try）以内
        raise ValueError(f"批次 {BATCH} 配置缺失")
    if BATCH == 3: ...
```

## 验证

- `test_worker_evidence.py`：subprocess 判活，确认进程跑到第 10/11 批仍 alive、stderr 有 `[批次 9] 数据非法`、stdout 有 `[批次 10] 处理中` —— **1 passed**。
- `test_worker_tmp.py`：批次 5/7 跳过语义未回归（好批有「完成」、坏批无「完成」且只在 stderr 留痕）—— **1 passed**。
- 全量哨兵：**34 passed**，无回归。

理由小结：根因不是「批次 9 数据坏」，而是「坏数据的处置逻辑没被边界覆盖」；因此修法只需把出口挪进边界，不改变任何批次的业务语义，也不降低健壮性——反而让配置缺失这类非预期坏批也享有同一套「跳过 + 留痕」待遇，流水线保持连续。

处方：把写在 try 体外、导致容错边界漏出口的 `raise`（批次 9 配置缺失）原样整行缩进一级挪进既有 try，复用原有 except 分支记日志并跳过该批。
