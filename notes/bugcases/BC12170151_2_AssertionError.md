# 病例 BC12170151：AssertionError

## 处方（复诊只读这段）
把 github TableFormat 的 lineabove/linebelowheader 换成 _pipe_line_with_colons，即可按列对齐输出冒号。

## 症状（报错栈末段）
```
FAILED test/test_output.py::test_simple_headerless_with_sep_line_with_padding_in_tablefmt
FAILED test/test_output.py::test_github - AssertionError
FAILED test/test_output.py::test_github_multiline - AssertionError
FAILED test/test_output.py::test_github_with_colalign - AssertionError
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
tabulate/__init__.py

## 根因与修法（完整复盘，供人深读）
全部通过：283 passed, 60 skipped，失败数从 4 变成 0。

修复总结：
- 4 个失败（`test_github`、`test_github_multiline`、`test_github_with_colalign`、`test_simple_headerless_with_sep_line_with_padding_in_tablefmt`）都源于同一个原因：github 表格式的分隔行未按列对齐写入 `:` 提示符。
- 修改：让 `github` 的 `lineabove`、`linebelowheader` 改用已有的 `_pipe_line_with_colons`（与 `pipe` 格式一致），只改 2 行。
