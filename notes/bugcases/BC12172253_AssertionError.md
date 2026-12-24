# 病例 BC12172253：AssertionError

## 处方（复诊只读这段）
把 `**\` 特殊分支的触发条件补上 `and i < end`，让结尾段的 `**\` 回落到通用段翻译路径，从而正常抛出 `_TrailingBackslashError`，再按 `errors` 处理。

## 症状（报错栈末段）
```
SUBFAILED(line='**\\', errors=None) tests/test_04_gitignore_spec.py::EscapedSlashTest::test_failures
SUBFAILED(line='**\\', errors='literal') tests/test_04_gitignore_spec.py::EscapedSlashTest::test_failures
SUBFAILED(line='**\\', errors='null') tests/test_04_gitignore_spec.py::EscapedSlashTest::test_failures
SUBFAILED(line='**\\', errors='raise') tests/test_04_gitignore_spec.py::EscapedSlashTest::test_failures
SUBFAILED(line='a/**\\', errors=None) tests/test_04_gitignore_spec.py::EscapedSlashTest::test_failures
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
pathspec/patterns/gitignore/spec.py

## 根因与修法（完整复盘，供人深读）
全部测试通过。

根因：`pathspec/patterns/gitignore/spec.py` 的 `_GitIgnoreSpecPattern__translate_segments` 里有一个针对 `**\` 的特殊分支。这个分支本来只用于“反斜杠转义了后面的 `/`”的情况，例如 `**\/` 会切分成 `['**\\', '']`；但它的判断条件没有限制 `i < end`，所以当 `**\` 恰好是**结尾段**时，它也会命中，于是产出 `(?s:.+)`，并且不报错地绕过了 `_translate_segment_glob` 中的结尾反斜杠检查（`_TrailingBackslashError`），导致 `**\`、`a/**\` 本应“永不匹配 / 报错”的非法模式反而生成了有效正则。
