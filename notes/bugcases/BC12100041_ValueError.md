# 病例 BC12100041：ValueError

## 处方（复诊只读这段）
大小写不敏感正则在转换查表前须归一化捕获串——月份名用 `m.capitalize()` 命中 `MONTHS_MAP`，同款问题可类推到 AM/PM、时区标识等其他枚举型查表。

## 症状（报错栈末段）
```
FAILED tests/test_bugs.py::test_case_insensitive_month_names - KeyError: 'jul'
ValueError: 指控书见 FAILED 行
```

## 涉及程序
parse/__init__.py

## 根因与修法（完整复盘，供人深读）
全绿。

## 病历

**症状**：`{:tg}` 解析 `"1/jul/2011"` 抛 `KeyError: 'jul'`（`parse/__init__.py:273`）。

**定位**：正则匹配是 `re.IGNORECASE`，捕获得来的月份名保留原始大小写（`jul`、`JUL`、`jULy`…），而 `MONTHS_MAP` 的键只有首字母大写的规范形式（`Jul`、`July`），查表必然 KeyError。

**修法**：查表前把捕获值归一化到规范形式 `m.capitalize()`，一处一行，未动测试、未重构。

**验证**：`tests/test_bugs.py` 13 passed；全量 114 passed, 1 skipped。

处方：大小写不敏感正则在转换查表前须归一化捕获串——月份名用 `m.capitalize()` 命中 `MONTHS_MAP`，同款问题可类推到 AM/PM、时区标识等其他枚举型查表。
