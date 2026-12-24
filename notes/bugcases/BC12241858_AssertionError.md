# 病例 BC12241858：AssertionError

## 处方（复诊只读这段）
在 statement_splitter 中保留 `BEGIN TRANSACTION` 的 `_seen_begin` 标记（不因 `TRANSACTION` 关键字重置），并把 `T.Whitespace.Newline` 纳入不清标记的空白类型，使分号处能正确回退 `_begin_depth` 并切分语句。

## 症状（报错栈末段）
```
FAILED tests/test_split.py::test_split_begin_transaction - assert 1 == 4
FAILED tests/test_split.py::test_split_begin_transaction_formatted - assert 1...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/engine/statement_splitter.py

## 根因与修法（完整复盘，供人深读）
两处失败按先后顺序逐个处理，现在均已通过，全量测试套件也全部通过：479 passed, 2 xfailed, 1 xpassed。

**根因**：在 `sqlparse/engine/statement_splitter.py` 中，`BEGIN` 会把 `_begin_depth` 加 1（`_seen_begin=True`）。后续只要出现任意一个非空白、非注释 token，`_seen_begin` 就会被清零。因此，`BEGIN TRANSACTION;` 里的 `TRANSACTION` 会把 `_seen_begin` 清掉；到分号 `;` 时，“这是事务型 BEGIN、需要回退深度”的分支已经无法命中，`_begin_depth` 便卡在 1，于是后面所有分号都被当成块内分号，整个脚本无法被切分，只产出 1 条语句。

**两刀（串行验证）**：
1. 让 `_seen_begin` 在 `BEGIN` 之后紧跟 `TRANSACTION` 时不会被重置 → 单行版本 `test_split_begin_transaction` 通过。
2. 原排除列表只列了 `T.Whitespace`，但换行 token 的类型是更细的 `T.Whitespace.Newline`；由于 tuple 的 `==` 比较不相等，换行仍会清掉 `_seen_begin`，所以补上 `T.Whitespace.Newline` → 格式化版本通过。
