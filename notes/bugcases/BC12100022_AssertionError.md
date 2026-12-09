# 病例 BC12100022：AssertionError

## 处方（复诊只读这段）
把 `strf_date_convert` 中纯时间的返回从 `dt.time()` 换成 `dt.timetz()`，避免 `%z` 解析出的 tzinfo 被 `.time()` 丢弃。

## 症状（报错栈末段）
```
FAILED tests/test_parse.py::test_flexible_time_preserves_timezone[+0530] - as...
FAILED tests/test_parse.py::test_flexible_time_preserves_timezone[-0430] - as...
FAILED tests/test_parse.py::test_flexible_time_preserves_timezone[+00:00] - a...
FAILED tests/test_parse.py::test_flexible_time_preserves_timezone[+0000] - as...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
parse/__init__.py

## 根因与修法（完整复盘，供人深读）
全绿：102 passed, 1 skipped。

## 病历

**症状**：`parse.parse('{:%H:%M:%S%z}', '12:34:56+0530')` 返回的 `time` 对象 `tzinfo` 为 `None`，`%z` 偏移被静默丢弃；带 `%z` 的 4 个参数化用例全挂，而不带时区的用例（`test_time_without_timezone_stays_naive`）通过——说明问题不在正则匹配（偏移是匹配到的），而在类型转换的出口。

**定位路径**：
1. `%z` 走的是 `_handle_field` 中 `any(k in type for k in dt_format_to_regex)` 分支 → `partial(strf_date_convert, type=type)`，即走 `strptime` 通用通道，而非老式的 `date_convert`。
2. 读 `strf_date_convert`（第 276 行）：它判断 `is_time`（`%H/%M/%S/%f/%z` 等）后返回 `dt.time()`。
3. `datetime.time()` 的语义是「剥掉时区」——即使 `dt` 本身携带 `tzinfo`，`.time()` 也只取钟面值。这正是断言里 `datetime.time(12,34,56)` 与 `tzinfo=...` 的差异来源。对照组 `date_convert` 用的是 `time(H,M,S,u,tzinfo=tz)`，显式传了 tz，所以老通道没这个 bug。

**处方**：`strf_date_convert` 纯时间分支由 `dt.time()` 改为 `dt.timetz()`，保留 `%z` 解析出的 `tzinfo`。

一点提醒：`timetz()` 是全局行为改动——若有 `%z` 之外的隐式时区来源（如 `datetime.today()` 参与构造）也可能一并透出，但本例中 `is_time` 分支不涉及日期推断，且 51 个原有用例全部保持通过，风险已由测试面覆盖。

**收工总结**：`strf_date_convert` 的时间分支原先用 `.time()` 把 `strptime` 解析出的 `tzinfo` 剥掉了，改为 `.timetz()` 保留偏移后 4 个失败用例与全量 102 项均通过。

处方：把 `strf_date_convert` 中纯时间的返回从 `dt.time()` 换成 `dt.timetz()`，避免 `%z` 解析出的 tzinfo 被 `.time()` 丢弃。
