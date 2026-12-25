# 病例 BC12260235：IndexError

## 处方（复诊只读这段）
畸形 CASE 分支为 None 时跳过 insert_before，空括号去空白前用 len(tokens)>2 守卫索引。

## 症状（报错栈末段）
```
FAILED tests/test_regressions.py::test_format_malformed_input_does_not_crash[( as )-options0]
FAILED tests/test_regressions.py::test_format_malformed_input_does_not_crash[( as )-options1]
FAILED tests/test_regressions.py::test_format_malformed_input_does_not_crash[( :: )-options2]
FAILED tests/test_regressions.py::test_format_malformed_input_does_not_crash[case , end-options3]
FAILED tests/test_regressions.py::test_format_malformed_input_does_not_crash[case when a then begin b end else c end-options4]
IndexError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/filters/aligned_indent.py、sqlparse/filters/others.py

## 根因与修法（完整复盘，供人深读）
全绿。

修了两处畸形输入下的越界崩溃：
1. `sqlparse/filters/aligned_indent.py` 的 `_process_case`：`case , end` / `case when ... end` 这类缺少 END（或 case 分支为空）的畸形 CASE，`token_next_by` 返回 `None`，被无条件 append 进 cases 列表，随后 `stmt = value[0]` 为 `None`，`tlist.insert_before(None, ...)` → `token_index(None)` 抛 `ValueError`。改为仅在 `end_token is not None` 时才追加该 end case。
2. `sqlparse/filters/others.py` 的 `_stripws_parenthesis`：`( as )`、`( :: )` 去空白后括号内只剩 0~1 个 token，`tlist.tokens[1]` / `tokens[-2]` 越界 `IndexError`。三处循环/判断加上 `len(tlist.tokens) > 2` 守卫。

验证：`tests/test_regressions.py` 98 passed；全量 `run_tests` 511 passed, 2 xfailed, 1 xpassed。
