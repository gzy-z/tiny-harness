# 病例 BC12242307：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_items.py::test_float_round_without_digits_returns_integer[omitted--3.5]
FAILED tests/test_items.py::test_float_round_without_digits_returns_integer[omitted--2.5]
FAILED tests/test_items.py::test_float_round_without_digits_returns_integer[omitted-2.5]
FAILED tests/test_items.py::test_float_round_without_digits_returns_integer[omitted-3.5]
FAILED tests/test_items.py::test_float_round_without_digits_returns_integer[none--3.5]
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
tomlkit/items.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
