# 病例 BC11281635：ValueError

## 处方（复诊只读这段）
容错边界漏出口——raise 写在 try 体外的批次，挪进 try 缩进一级即愈（原样保留不删，复用既有 except 分支）。

## 症状（报错栈末段）
```
ValueError: 批次 9 配置缺失

```

## 涉及程序
worker.py

## 根因与修法（Agent 复盘原文）
修复完成，两个测试全绿：全量哨兵 `28 passed`，专项取证 `test_worker_evidence.py` `1 passed`。

## 根因

`worker.py` 是一条 `while True` 常驻流水线。病历里的历史修复**只覆盖了 `try` 体内部的批次**（3、5、7），而批次 9 的 `raise ValueError("批次 9 配置缺失")` 写在 `try` **外面**：

```python
    if BATCH == 9:
        raise ValueError(...)      # ← 异常边界之外
    try:
        ...
    except (ValueError, ZeroDivisionError):
```

所以第 9 批的 `ValueError` 没有任何一层接得住，直接冒到模块顶层 → 解释器终止 → 整个 worker 死掉，第 10 批往后全部被带走。这跟病历里记的是同一个病（容错粒度错了），只是**病灶位置没被前一次修复圈进去**：边界画在了 `try` 上，而雷埋在了 `try` 之上。这也解释了为什么“之前修过同类型问题”但今天照样崩——那次修的是同一类的另一个实例。

## 修法（最小改动）

把那一行 `raise` 挪进 `try` 体，缩进一级，其余一字未动：

```python
    try:
        if BATCH == 9:
            raise ValueError(f"批次 {BATCH} 配置缺失")
        if BATCH == 3:
        ...
```

- **`raise` 原样保留**：坏数据的现场没被删掉，只是被纳入了可捕获范围；`except` 里的 `type(e).__name__: e` 会把 `ValueError: 批次 9 配置缺失` 完整打进 stderr，排查线索不丢。
- **复用既有 `except` 分支**：坏批打印 `[批次 9] 数据非法，已跳过: ...` 到 stderr 后 `continue`，好批照常 `完成`。没新增第二个 `except`，也没改日志格式——stderr 的选择沿用病历的理由（不污染下游按 stdout 解析“完成”标记的流）。
- **仍精确捕获 `(ValueError, ZeroDivisionError)`，不是裸 `except:`**：Ctrl+C / `KeyboardInterrupt` 依旧能正常停下来，常驻进程不会变成杀不掉。

没有采用的修法：删掉 `raise` 假装正常（坏配置被当好东西处理，下游拿垃圾结果）；裸 `except:`（吞掉 Ctrl+C）；给批次 9 单独 try（那等于承认边界画错两次，且下一个雷还得再补一次）。

## 两点提醒

1. **`test_worker_evidence.py` 没进 `pytest.ini` 的 `testpaths`**。它是目前唯一能抓住这个崩溃的测试（靠 `poll()` 判活过第 9 批），却不在默认哨兵清单里——也就是说 `pytest` 全绿并不能证明 worker 不崩，我这次是全量 28 green 之后单独手跑才确认的。建议把它补进 `testpaths`（文件里注明“加新哨兵记得补一行”，这条正是漏网的）。
2. `_ = 10 / (BATCH - 3)` 那行缩进多了一层（`if` 下 8 空格），法律上合法、不是本次病因，我按最小改动原则没碰它。但它是靠“多余缩进只是普通语句”才碰巧等价于期望语义的，读起来像 bug，后续可以顺手规范化。

另外沿用病历的提醒：坏批只打日志不重试，长期无人值守可能持续丢数据而无人察觉。建议给“非法批次计数”加指标或阈值告警——那是独立于本次崩溃修复的另一件事，我没有顺手加进去。
