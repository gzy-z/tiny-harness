# 病例 BC12190248：OverflowError

## 处方（复诊只读这段）
intcomma 里把 `math.isfinite(float(value))` 的有限性检查限定为非 int 类型，超大整数直接走 `f"{value:,}"` 格式化，避开 float 溢出。

## 症状（报错栈末段）
```
FAILED tests/test_number.py::test_intcomma_large_integer[1] - OverflowError: ...
FAILED tests/test_number.py::test_intcomma_large_integer[-1] - OverflowError:...
OverflowError: 指控书见 FAILED 行
```

## 涉及程序
src/humanize/number.py

## 根因与修法（完整复盘，供人深读）
全量运行测试结果：711 个测试通过，0 个失败（15 个 error 全部来自 `test_benchmarks.py` 缺少 `benchmark` fixture（pytest-benchmark 插件未安装），属于环境问题，与本 bug 无关）。

**定位**
`intcomma` 在非字符串分支先用 `math.isfinite(float(value))` 做有限性检查。对超大 `int`（如 `10**400`），`float()` 转换直接抛 `OverflowError`，而 except 只捕获 `TypeError/ValueError`，于是 400+ 位的整数在真正格式化前就炸了。

**修法**
`int` 不可能是 NaN/Inf，也无需 float 转换，故对该检查加 `isinstance(value, int)` 守卫跳过（字符串分支保留原逻辑，因为 `float("nan")` 那类用例仍靠它返回 `NaN`/`±Inf`）。
