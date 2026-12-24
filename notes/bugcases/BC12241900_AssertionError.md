# 病例 BC12241900：AssertionError

## 处方（复诊只读这段）
`output_format='python'/'php' 输出转义时，须先判 token 是否含引号或反斜杠，并先将 \ 替换为 \\ 再转义引号。`

## 症状（报错栈末段）
```
FAILED tests/test_format.py::TestOutputFormat::test_python_escapes_backslashes
FAILED tests/test_format.py::TestOutputFormat::test_php_escapes_backslashes
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/filters/output.py

## 根因与修法（完整复盘，供人深读）
全绿：496 项通过，2 项 xfailed，1 项 xpassed。

## 收工总结

**根因**（`sqlparse/filters/output.py`，GHSA-3496-9g83-7v6x 回归）：

- `OutputPythonFilter._process`（约第 66 行）和 `OutputPHPFilter._process`（约第 115 行）两处原先的转义逻辑都只有一条：`elif "'"/'"' in token.value: ...replace(quote, '\' + quote)`。
- 两个问题：
  1. **反斜杠根本没转义**：`select '\foo\'` 中的 `\f`、`\` 原样输出，而在生成的 Python/PHP 字符串字面量里，`\'` 会被当成被反斜杠转义过的引号——攻击者可用 `\` 把引号“吃掉”，从而越出字符串字面量注入代码。
  2. **触发条件只盯引号**：即使 token 里含反斜杠但无引号（如 `\foo`），也不会被处理，转义条件漏判。
- 正确顺序必须是**先转义反斜杠、再转义引号**；否则先给引号加的 `\` 会被二次加倍。

**修法**：两个 filter 各自把条件从“含引号”放宽为“含引号或含反斜杠”，并在替换引号之前插入 `token.value.replace('\\', '\\\\')`。按规则逐颗修复：先改 python filter，再改 php filter，最后用全量 `run_tests` 验证：496 项通过、0 项失败。
