# 病例 BC12190249：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_filesize.py::test_naturalsize[test_args70-1.0 MB] - Asserti...
FAILED tests/test_filesize.py::test_naturalsize[test_args71-1.0 GB] - Asserti...
FAILED tests/test_filesize.py::test_naturalsize[test_args72-1.0 TB] - Asserti...
FAILED tests/test_filesize.py::test_naturalsize[test_args73-1.0 MiB] - Assert...
FAILED tests/test_filesize.py::test_naturalsize[test_args74-1.0 GiB] - Assert...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
src/humanize/filesize.py

## 根因与修法（完整复盘，供人深读）
(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)
