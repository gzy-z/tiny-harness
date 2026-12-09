# 病例 BC12100021：AssertionError

## 处方（复诊只读这段）
在 f/F 类型的正则生成处，当 precision 为 "0" 时改用 `\d+`（允许无小数点），使解析器与 precision 0 的格式化输出一致。

## 症状（报错栈末段）
```
FAILED tests/test_parse.py::test_numbers - AssertionError: 'a 12 b' does not ...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
parse/__init__.py

## 根因与修法（完整复盘，供人深读）
全绿：97 passed, 1 skipped。

## 病历

**症状**：`a {:.0f} b` 无法解析 `a 12 b`；生成的正则 `([-+ ]?\d*\.\d+)` 强制要求小数点。

**根因**：`Parser._generate_expression` 里 `type in ("f", "F")` 分支固定用 `\d*\.\d+`。但 Python 的 `format(12.0, '.0f')` 输出是 `'12'`（precision 为 0 时省略小数点，这正是 issue #159 的情形），于是正则与真实格式化的输出对不上，解析返回 None。

**修法**：只在 `format["precision"] == "0"` 时把 f/F 的数值部分换成 `\d+`，其余 `{:f}` 行为（必须有小数点、`.121`、`-.121` 等）完全不变，因此原有断言（含 `n("a {:.0f} b", "a 12.0 b", None)`）仍成立。

**未顺手改的**：`e`/`g` 的 precision 0 也有同类理论问题，但无测试覆盖，按最小修改原则不动。

处方：在 f/F 类型的正则生成处，当 precision 为 "0" 时改用 `\d+`（允许无小数点），使解析器与 precision 0 的格式化输出一致。
