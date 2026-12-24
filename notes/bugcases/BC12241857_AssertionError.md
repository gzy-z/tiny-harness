# 病例 BC12241857：AssertionError

## 处方（复诊只读这段）
把 `group_functions` 中 CTAS 的 `AS` 关键字判断改为 `.upper()` 大小写不敏感，与同类关键字判断保持一致。

## 症状（报错栈末段）
```
FAILED tests/test_grouping.py::test_grouping_alias_ctas_lowercase_as - Assert...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/engine/grouping.py

## 根因与修法（完整复盘，供人深读）
**诊断与修复**

- 病因：`sqlparse/engine/grouping.py` 的 `group_functions` 在检测 CTAS 时，对 `CREATE` 和 `TABLE` 使用了 `.upper()`，但判断 `AS` 时用的是大小写敏感的 `tmp_token.value == 'AS'`。因此，当语句写成小写 `create table ... as select` 时，`has_as` 仍为 `False`，函数就会提前 `return`，跳过整个 SELECT 体的函数分组；于是 `coalesce(t1.col1, 0)` 没有被合并为 Function，`as col1` 也无法被 `group_aliased` 识别，`get_alias()` 返回 `None`。
- 修法：只改这一处，把 `tmp_token.value` 改为 `tmp_token.value.upper()`，使其与相邻的 `CREATE`、`TABLE` 判断保持一致。

验证：全量 `run_tests` → **488 passed, 2 xfailed, 1 xpassed**，没有失败用例。
