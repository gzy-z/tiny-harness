# 病例 BC12220224：OverflowError

## 处方（复诊只读这段）
将 `numeric_range.__eq__` 与 `__hash__` 中的 `len(self)/len(other)` 换成已有的任意精度缓存属性 `self._len`/`other._len`，绕开 `len()` 的 `Py_ssize_t` 溢出限制。

## 症状（报错栈末段）
```
ngeTest
SUBFAILED(args1=(0, 1000000000000000000000000000000, 2), args2=(0, 999999999999999999999999999999, 2)) tests/test_more.py::NumericRangeTests
SUBFAILED(args1=(1000000000000000000000000000000, 0, -2), args2=(1000000000000000000000000000000, 1, -2)) tests/test_more.py::NumericRangeTe
SUBFAILED(args1=(0, 1000000000000000000000000000000, 1), args2=(0, 1000000000000000000000000000001, 1)) tests/test_more.py::NumericRangeTest
SUBFAILED(args1=(0, 1000000000000000000000000000000, 1), args2=(1, 1000000000000000000000000000001, 1)) tests/test_more.py::NumericRangeTest
OverflowError: 指控书见 FAILED 行
```

## 涉及程序
more_itertools/more.py

## 根因与修法（完整复盘，供人深读）
全绿通过：`626 passed, 11327 subtests passed`（test_more.py），全量 `771 passed, 21203 subtests passed`。

**根因**：`numeric_range.__len__` 返回内部的 `_len`，这是任意精度的 Python int。但在 `__eq__` 和 `__hash__` 中，代码调用了 `len(self)`，而 `len()` 的返回值必须能放进 `Py_ssize_t`。当 range 的长度超过 `maxsize`（例如 `10**30`）时，就会抛出 `OverflowError`。内置 `range` 在 CPython 内部直接把 `length` 当作 Python 的 long 对象使用，因此不会溢出；所以测试要求两者在超大区间上的 eq 和 hash 行为一致。

**修改方式**（在 `more_itertools/more.py` 中完成两处最小改动，且都复用已有的 `_len` 缓存属性）：
1. `__eq__`：把 `len_self = len(self)` 和 `len(other)` 改为 `self._len`、`other._len`。
2. `__hash__`：把 `len_self = len(self)` 改为 `self._len`。

修改后，`hash((len_self, start, step))` 的算法本身与 CPython 一致，不再因为长度需要放进 ssize_t 而溢出，6 条 `test_eq_above_maxsize` 和 3 条 `test_hash_above_maxsize` 全部通过。
