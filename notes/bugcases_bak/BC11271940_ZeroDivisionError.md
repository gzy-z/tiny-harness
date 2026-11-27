# 病例 BC11271940：ZeroDivisionError

## 症状（报错栈末段）
```
ZeroDivisionError: division by zero

```

## 涉及程序
worker.py

## 根因与修法（Agent 复盘原文）
(圈数耗尽。阶段性发现：
mp.py` 可能没被收集。确认一下：
已确认失败点。现在修根因：批次 3 抛的是 `ZeroDivisionError`，而 `try` 只捕获 `ValueError`，所以除零异常直接穿透 try/except 打死整个进程。修法是把"坏数据/坏批"的处理分支扩到除零这类计算异常（保留除零那一行，不删）：
还在同一行失败。先看进程真实输出，判断是真崩了还是测试断言本身的平台问题：
这个失败在**第 20 行的 `assert p.returncode != 1`** —— 该断言本身在 Windows 上不可靠（`Popen.terminate()` 在 Windows 走 `TerminateProcess`，返回码就是 1），所以无论 worker 修没修好它都会挂。我要独立取证，确认 worker 到底还崩不崩。写一个抓原始输出的探针测试：
取证清楚了：**worker 已经不崩了**——它一路跑到第 11 批，3/5/7 批都记了日志并跳过。`RC = 1` 是因为 `p.terminate()` 在 Windows 下走 `TerminateProcess`，返回码恒为 1（进程当时还活着，正在跑第 11 批）。

也就是说 `test_worker_tmp.py` 第 20 行那条断言在 Windows 上永远不会通过，跟修没修无关。下面用原始代码反向验证这一点：
建议：基于以上直接总结，勿从零重做)
