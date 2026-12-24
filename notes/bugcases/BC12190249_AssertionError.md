# 病例 BC12190249：AssertionError

## 处方（复诊只读这段）
把 `fractional()` 的整数判定从 `whole_number and not numerator and denominator == 1` 改为 `denominator == 1`，返回 `whole_number + numerator`，让 0/近整数浮点约分成 1/1 时正确折叠为整数。

## 症状（报错栈末段）
```
FAILED tests/test_number.py::test_fractional[0-0] - AssertionError: assert '0...
FAILED tests/test_number.py::test_fractional[0.0-0] - AssertionError: assert ...
FAILED tests/test_number.py::test_fractional[2.9999999-3] - AssertionError: a...
FAILED tests/test_number.py::test_fractional[0.9999999-1] - AssertionError: a...
FAILED tests/test_number.py::test_fractional[-2.9999999--3] - AssertionError:...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
src/humanize/number.py

## 根因与修法（完整复盘，供人深读）
问题已定位并修复。

**Bug 位置**：`src/humanize/number.py` 中的 `fractional()` 函数。

**原因**：原来的整数判断条件

```python
if whole_number and not numerator and denominator == 1:
```

这里要求 `whole_number` 为真，因此**整数部分的绝对值小于 1** 的情况全部落到后面去拼分数了：

- `0` / `0.0`：`whole_number == 0` 为假 → 返回 `"0/1"` 而不是 `"0"`
- `0.9999999` → `Fraction(0.9999999).limit_denominator(1000)` 恰好约成 `1/1`，`whole_number == 0` → 返回 `"1/1"`
- `2.9999999` → `whole_number == 2`，`frac = 1/1`，`numerator == 1` 使 `not numerator` 为假 → 返回 `"2 1/1"`
- `-2.9999999` → 同理，返回 `"-2 1/1"`

**修法**：把判断收敛为「分母为 1 即为整数」，并把 `numerator`（此时为 ±1）并入整数部分：

```python
if denominator == 1:
    return f"{whole_number + numerator:.0f}"
```

`0 + 0 = 0`、`0 + 1 = 1`、`2 + 1 = 3`、`-2 + (-1) = -3`，四例同时对上，且不再依赖 `whole_number` 是否为真。

**验证**：`tests/test_number.py` 232 passed 全绿；全量 705 passed。剩余 15 errors 是 `tests/test_benchmarks.py` 缺 `benchmark` fixture（未安装 pytest-benchmark），属预存环境问题，与本次改动无关。
