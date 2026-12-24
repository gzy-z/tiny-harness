# 病例 BC12170152：AssertionError

## 处方（复诊只读这段）
对 `_asciidoc_row` 拼接出的 `data_line` 补上 `.rstrip()`，让 callable 行格式与 `_build_simple_row` 一样去掉尾随空格。

## 症状（报错栈末段）
```
FAILED test/test_output.py::test_asciidoc - AssertionError
FAILED test/test_output.py::test_asciidoc_headerless - AssertionError
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
tabulate/__init__.py

## 根因与修法（完整复盘，供人深读）
全部通过。

**根因**：`_asciidoc_row` 是可调用的行格式（callable rowfmt），它不会经过 `_build_simple_row` 的 `.rstrip()`，因此 asciidoc 的每一行（表头行和数据行）都会保留尾随空格。其他格式走 `_build_simple_row`，末尾空格已经被去掉。

**修复**：在 `_asciidoc_row` 里拼接出 data_line 后立即调用 `.rstrip()`，只改一行，不影响其他格式。

验证：`test/test_output.py` 178 passed / 21 skipped；全量 281 passed / 60 skipped，全部通过。
