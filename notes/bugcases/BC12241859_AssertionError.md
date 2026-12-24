# 病例 BC12241859：AssertionError

## 处方（复诊只读这段）
在 statement_splitter 的 BEGIN 分支，把「只有 _is_create 才提升 split level」改为「_is_create 或 BEGIN 前已有非空白 token 才提升 split level」，从而保护函数、触发器体内的分号，同时不误伤事务开头的 BEGIN。

## 症状（报错栈末段）
```
FAILED tests/test_split.py::test_split_begin_end_semicolons - AssertionError:...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/engine/statement_splitter.py

## 根因与修法（完整复盘，供人深读）
全绿：477 passed, 2 xfailed, 1 xpassed。

诊断与修复经过：
1. 假设：`sqlparse/engine/statement_splitter.py` 未把 `BEGIN...END` 当作不可切分的块，因此块内分号把语句切开。定位后确认根因在 `_change_splitlevel` 的 `BEGIN` 分支：它只在 `self._is_create` 为真时返回 `1`，提升 split level，所以 `WITH FUNCTION ... BEGIN ... END` 这类不以 `CREATE` 开头的块里的分号把语句切成 4 段。
2. 第一版改动：该分支无条件 `return 1`，修好了 issue809，但使 `test_split_begintag` 失败：`begin; update ...; commit;` 里的 `BEGIN` 被当作块起始，导致语句不再切分。
3. 最终改动（最小改动，只动这一处）：`BEGIN` 分支改为当 `self._is_create` 为真，或当前语句已有非空白 token 时返回 `1`；这样 `BEGIN` 出现在语句开头时仍视为事务开始，不影响切分，而嵌套在 `WITH FUNCTION`、`CREATE` 等语句中的 `BEGIN` 会开启保护块。该改动同时满足 issue809、issue812、mysql_handler、begintag、begintag_2 全部相关用例。
