# 病例 BC12220147：ValueError

## 处方（复诊只读这段）
在 `chunked_even` 取元素前先做参数校验——`n < 0` 抛 `ValueError('n must be at least 0')`，`n == 0` 直接 `return` 空生成器。

## 症状（报错栈末段）
```
FAILED tests/test_more.py::ChunkedEvenTests::test_negative_chunk_size - Asser...
FAILED tests/test_more.py::ChunkedEvenTests::test_zero_chunk_size - ValueErro...
ValueError: 指控书见 FAILED 行
```

## 涉及程序
more_itertools/more.py

## 根因与修法（完整复盘，供人深读）
修复完成，全部通过（767 passed, 21194 subtests passed）。

**病因**：`chunked_even()` 未对 `n` 做边界校验，直接把非法值传给了 `islice`：
- `n = 0` → `islice(..., 0, None, 0)` 抛出 `ValueError: Step for islice() must be a positive integer or None.`，而测试期望像其他 `chunked*` 系列函数一样返回空结果，并且不消耗源迭代器。
- `n = -1` → 也由 `islice` 抛出它自己的错误消息，而不是 `ValueError('n must be at least 0')`。

**修法**（`more_itertools/more.py` 的 `chunked_even` 开头，位于 `iterator = iter(iterable)` 之后）：
```python
if n < 0:
    raise ValueError('n must be at least 0')
if n == 0:
    return
```
由于该函数是生成器，`return` 使 `list(...)` 得到 `[]`，且在校验前没有从 `iterator` 取任何元素，源迭代器保持完整（满足 `list(source) == list('ABC')` 的断言）。
