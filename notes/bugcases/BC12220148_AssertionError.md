# 病例 BC12220148：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
SUBFAILED(window_size=2) tests/test_more.py::ReplaceTests::test_empty_iterable_window_size
SUBFAILED(window_size=3) tests/test_more.py::ReplaceTests::test_empty_iterable_window_size
FAILED tests/test_more.py::ReplaceTests::test_empty_iterable_window_size_match
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
more_itertools/more.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
