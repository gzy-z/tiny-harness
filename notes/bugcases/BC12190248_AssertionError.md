# 病例 BC12190248：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_time.py::test_naturaldelta[test_input34-3 years] - Assertio...
FAILED tests/test_time.py::test_naturaldelta[test_input35-3 years] - Assertio...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
src/humanize/time.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
