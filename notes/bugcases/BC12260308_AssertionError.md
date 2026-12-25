# 病例 BC12260308：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_utils.py::test_escape_string_str_subclass_stays_plain_str
FAILED tests/test_utils.py::test_dumps_str_enum_writes_value - assert 'color ...
FAILED tests/test_utils.py::test_dumps_str_subclass_with_custom_str_round_trips
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
tomlkit/_utils.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
