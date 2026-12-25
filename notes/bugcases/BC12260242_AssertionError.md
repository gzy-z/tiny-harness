# 病例 BC12260242：AssertionError

## 处方（复诊只读这段）
在 OutputPHPFilter 的 PHP 双引号字符串 token 转义链（先 `\` 后 `"`）末尾补上 `.replace('$', '\\$')`，把变量插值符号一并转义。

## 症状（报错栈末段）
```
[SELECT '$name'-$sql = "SELECT '\\$name'";]
FAILED tests/test_format.py::TestOutputFormat::test_php_escapes_dollar_signs[SELECT '${expr}'-$sql = "SELECT '\\${expr}'";]
FAILED tests/test_format.py::TestOutputFormat::test_php_escapes_dollar_signs[SELECT '{${expr}}'-$sql = "SELECT '{\\${expr}}'";]
FAILED tests/test_format.py::TestOutputFormat::test_php_escapes_dollar_signs[SELECT '{$obj->prop}'-$sql = "SELECT '{\\$obj->prop}'";]
FAILED tests/test_format.py::TestOutputFormat::test_php_escapes_dollar_signs[SELECT $body$text$body$-$sql = "SELECT \\$body\\$text\\$body\\$
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/filters/output.py

## 根因与修法（完整复盘，供人深读）
全部通过：`517 passed, 2 xfailed, 1 xpassed`。

**根因**：`sqlparse/filters/output.py` 中 `OutputPHPFilter._process` 把 token 写入 PHP 双引号字符串时只转义了 `\` 和 `"`，遗漏了 `$`。PHP 双引号字符串会做变量插值（`$name`、`${expr}`、`{$obj->prop}`、`$body$...$body$`），因此这些 PHP 代码中可被注入，也正是测试里预期的 `\$` 未出现。

**修法**：在原有转义链末尾追加 `.replace('$', '\\$')`，保持先转义反斜杠、再转义引号与 `$` 的顺序，避免把新加的 `\$` 再被反斜杠转义成 `\\$`。
