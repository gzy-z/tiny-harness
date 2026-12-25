# 病例 BC12260259：ParseError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_parser.py::test_parser_rejects_non_toml_whitespace_after_numbers[a=1\x0b\n]
FAILED tests/test_parser.py::test_parser_rejects_non_toml_whitespace_after_numbers[a=1.5\x0c\n]
FAILED tests/test_parser.py::test_parser_rejects_non_toml_whitespace_after_numbers[a=0x1\x0b\n]
FAILED tests/test_parser.py::test_parser_rejects_non_toml_whitespace_after_numbers[a=0b1\x0b\n]
FAILED tests/test_parser.py::test_parser_rejects_non_toml_whitespace_after_numbers[a=0o7\x0c\n]
ParseError: 指控书见 FAILED 行
```

## 涉及程序
tomlkit/parser.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
