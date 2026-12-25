# 病例 BC12260402：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_toml_document.py::test_string_output_order_is_preserved_for_out_of_order_tables_separated_by_aot
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
tomlkit/container.py

## 根因与修法（完整复盘，供人深读）
(圈数耗尽。阶段性发现：
定位：在 container.py 的 `append` 中，super table 合并分支的判断依赖 `_table_keys[-1] != current_body_element[0]`，而 `_table_keys` 只在 `_raw_append` 里为 **Table** 记录 key（AoT 因为 `is_table()` 为 False 不记录）。因此 `[tool.poetry]` → `[[plugins]]` → `[tool.other]` 时 `_table_keys[-1]` 仍是 `tool`，`[tool.other]` 被误判为"紧接着的表"而合并进前面的 `tool` super table，原始顺序丢失。

改法：让 AoT 也进 `_table_keys`（一行）。
建议：基于以上直接总结，勿从零重做)
