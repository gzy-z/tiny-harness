# 病例 BC12260427：AssertionError

## 处方（复诊只读这段）
`bucket` 的默认 validator 回退必须用 `is None` 判空而非真值测试，否则 falsey 可调用对象会被静默丢弃。

## 症状（报错栈末段）
```
FAILED tests/test_more.py::BucketTests::test_falsey_validator_is_honoured - A...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
more_itertools/more.py

## 根因与修法（完整复盘，供人深读）
全量测试全绿：768 passed, 21202 subtests passed。

**病因**：`more_itertools/more.py` 中 `bucket.__init__` 用 `self._validator = validator or (lambda x: True)` 来判断是否传入 validator。当 validator 是一个 falsey 但可调用的对象（如空 `set` 子类实例，`bool(allowed) == False`）时，它会被判为「未传入」，替换成恒真默认校验器，导致所有值都被接受。

**修复**：改为 `validator is None` 显式判断：

```python
self._validator = (lambda x: True) if validator is None else validator
```

**验证**：`tests/test_more.py` 620 passed（含 `test_falsey_validator_is_honoured`）；全量哨兵 768 passed / 21202 subtests passed。
