# 病例 BC12100041：AssertionError

## 处方（复诊只读这段）
对小写敏感的文本枚举（AM/PM、Z、月名等）在转换前统一 `.strip().upper()` 归一化并与大小写不敏感的正则保持一致，同时对可能为 None 的分组先做 None 守卫。

## 症状（报错栈末段）
```
FAILED tests/test_parse.py::test_datetimes - assert datetime.time(10, 21, 36)...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
parse/__init__.py

## 根因与修法（完整复盘，供人深读）
全部通过：102 passed, 1 skipped。

## 调试报告

**病灶**：`parse/__init__.py` 的 `date_convert()` 中，正则模式本身对 meridiem（AM/PM）和 Zulu 时区大小写不敏感，但转换代码用严格等值比较：
- `if am == "AM"` / `elif am == "PM"` —— 小写 `pm` 匹配成功却未做 +12 小时换算，得到 `time(10,21,36)` 而非 `time(22,21,36)`。
- `if tz == "Z"` —— 小写 `z` 落到数值偏移分支，`int()` 抛 `ValueError: invalid literal`。

这正是"匹配宽松、转换严格"的不对称 bug，两处同源。

**修法（最小改动，2 处，各一行）**：
1. `am = am.strip()` → `am = am.strip().upper()`
2. `if tz == "Z":` → `if tz is not None and tz.strip().upper() == "Z":`（顺带避免 `tz` 为 None 时对 None 调 `.strip()`）

未触碰测试文件，未做任何顺手重构。注意第二条之所以要 `tz is not None` 守卫，是因为原代码里 `if tz is not None: tz = groups[tz]` 之后 `tz` 仍可能为 `None`（组存在但未参与匹配时），直接 `.strip()` 会引出新的 `AttributeError` —— 这类"修一个崩一个"的连锁，根源都在同一处：**先归一化再判断，别让字符串比较承担大小写契约**。

处方：对小写敏感的文本枚举（AM/PM、Z、月名等）在转换前统一 `.strip().upper()` 归一化并与大小写不敏感的正则保持一致，同时对可能为 None 的分组先做 None 守卫。
