# 病例 BC12260250：SQLParseError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_cli.py::test_cli_inplace_keeps_file_on_format_error - sqlpa...
FAILED tests/test_cli.py::test_cli_outfile_keeps_file_on_format_error - sqlpa...
SQLParseError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/cli.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
