# 病例 BC12220150：AssertionError

## 处方（复诊只读这段）
把 all_unique 中对 key 的真值判断 `if key` 改为 `if key is not None`，避免 falsey 可调用 key 被忽略。

## 症状（报错栈末段）
```
FAILED tests/test_more.py::AllUniqueTests::test_falsey_key_is_honoured - Asse...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
more_itertools/more.py

## 根因与修法（完整复盘，供人深读）
全部测试通过 ✅

**定位过程**
- 用 `grep` 搜索 `def all_unique` 定位到 `more_itertools/more.py:4259`。
- 阅读实现后，在第 4281 行看到 `for element in map(key, iterable) if key else iterable:`。

**病因（已确认）**
代码用 `if key` 判断 key 是否为真值；当 key 是可调用对象但 `__bool__` 返回 `False`（例如测试中的 `CaseFold` 实例）时，这个条件不成立，于是退化为直接使用 `iterable` 本身，也就是把 `'A'`、`'B'`、`'C'`、`'b'` 当作比较依据，误判为全部唯一。

**修法（最小改动）**
```python
for element in map(key, iterable) if key is not None else iterable:
```
这样只有 `key is None` 才跳过 key；任何可调用对象即使为 falsey 也会被应用。

**验证**
`run_tests` 全量：769 passed, 21202 subtests passed。
