# 病例 BC12190247：OverflowError

## 处方（复诊只读这段）
负 timedelta 取绝对值别绕 datetime 换算，直接 `-delta`，避免大跨度溢出。

## 症状（报错栈末段）
```
FAILED tests/test_time.py::test_naturaltime[test_input29-7,995 years from now]
FAILED tests/test_time.py::test_naturaltime[test_input30-2,192 years from now]
FAILED tests/test_time.py::test_precisedelta_multiple_units[val13-seconds-2,191 years, 9 months and 10 days]
OverflowError: 指控书见 FAILED 行
```

## 涉及程序
src/humanize/time.py

## 根因与修法（完整复盘，供人深读）
修复完成。

**定位**：`src/humanize/time.py:55` 的 `_abs_timedelta()`。它对负的 `timedelta` 采用 `now - (now + delta)` 绕道日期换算，当 `delta` 很大（如 -800000 天）时 `now + delta` 超出 `datetime` 可表示范围，抛出 `OverflowError: date value out of range`。3 个红测试（2 个 `test_naturaltime`、1 个 `test_precisedelta_multiple_units`）都源于此同一根因。

**修法**：`timedelta` 本身是精确的可负数，取绝对值直接 `-delta` 即可，无需借助 `datetime` 绕行：

```python
if delta.days < 0:
    return -delta
return delta
```

**验证**：`tests/test_time.py` → **395 passed**（原 3 红全绿）。全量跑也是 732 passed / 134 skipped，仅剩 15 个 `test_benchmarks.py` 的 fixture 缺失 error（需 `pytest-benchmark` 插件，属环境预置问题，与本次 bug 无关）。
