# 病例 BC12100042：AttributeError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_bugs.py::test_copying_datetime_results[{:ti}-2026-11-02T10:30:00Z-None]
FAILED tests/test_bugs.py::test_copying_datetime_results[{:ti}-2026-11-02T10:30:00Z-0]
FAILED tests/test_bugs.py::test_copying_datetime_results[{:ti}-2026-11-02T10:30:00Z-1]
FAILED tests/test_bugs.py::test_copying_datetime_results[{:ti}-2026-11-02T10:30:00Z-2]
FAILED tests/test_bugs.py::test_copying_datetime_results[{:ti}-2026-11-02T10:30:00Z-3]
AttributeError: 指控书见 FAILED 行
```

## 涉及程序
parse/__init__.py

## 根因与修法（完整复盘，供人深读）
(圈数耗尽。阶段性发现：

建议：基于以上直接总结，勿从零重做)
