# 病例 BC12171948：AssertionError

## 处方（复诊只读这段）
在计算 requires_dir_descendant 前先用 _collapse_star_runs 折叠 orig_segs，使 `***`/`****` 段被识别为 globstar。

## 症状（报错栈末段）
```
SUBFAILED(path='d/', pattern='d/***/') tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c
SUBFAILED(path='d/top.txt', pattern='d/***/') tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c
SUBFAILED(path='d/top.txt', pattern='**/d/***/') tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c
AssertionError: 指控书见 FAILED 行（症状段手动补录——subtests 方言曾致提取瞎）
```

## 涉及程序
pathspec/patterns/gitignore/spec.py

## 根因与修法（完整复盘，供人深读）
全绿：304 passed, 996 skipped, 1664 subtests passed（此前为 18 failed，涉及 1630 subtests 和 304 个通过项）。

- 根因：`pathspec/patterns/gitignore/spec.py` 中，`requires_dir_descendant` 使用未折叠星号的 `orig_segs` 判断 `orig_segs[-2] == '**'`。对于由三个或更多星号构成的段（`***`、`****`），这个判断恒为 `False`，使 `d/***/`、`/d/****/`、`**/d/***/`、`a/**/***/` 这类末尾为目录 globstar 的模式丢失「必须包含后代目录段」的语义，于是它们错误地匹配了 `d/`、`d/top.txt`、`x/d/` 这些本不该被匹配的路径。
- 修法：在计算 `requires_dir_descendant` 之前，先用已有的 `_collapse_star_runs(orig_segs)` 折叠星号段，再做判断；只改这一处，测试文件未动。
