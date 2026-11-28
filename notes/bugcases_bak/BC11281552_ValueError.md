# 病例 BC11281552：ValueError

## 症状（报错栈末段）
```
ValueError: 批次 9 配置缺失

```

## 涉及程序
worker.py

## 根因与修法（Agent 复盘原文）
(圈数耗尽。阶段性发现：
 都在 `try` **里面**，能被打批兜住；但第 9 批的这条 `raise` 在 `try` **外面**，没有任何一层接住，于是直接冒到模块顶层，进程终止。也就是历史病历里那个「容错边界漏掉了一个出口」的同型复发。

修法：把这条 `raise` 挪进 `try`（原样保留，不删），让它进入已有的单批兜底范围。
失败在 `test_worker_tmp.py:20`，也就是 `assert p.returncode != 1` 这一行；它检查的不是 worker 的行为。项目里有一个 `test_rc_semantics.py`，正是为验证这一点而写的，我跑一下：
平台实测：健康进程被 `terminate()` 后 rc 也等于 1，与真崩溃**不可区分**；`test_worker_tmp.py` 的 `rc != 1` 断言在这个平台上是恒假，是测试本身的缺陷，与 worker 行为无关。

我用独立探针核实 worker 真实行为（`_probe_worker.py` 已在仓库里）：
`test_worker_evidence.py` 已经通过，它用 `poll()` 判断进程是否存活，不依赖 returncode 语义：第 9 批之后进程仍然活着，stderr 里有 `[批次 9] 数据非法`，stdout 里有第 10 或第 11 批。我再抓一份完整输出做证据：
建议：基于以上直接总结，勿从零重做)
