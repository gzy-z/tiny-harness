# 静态任务集复验（bench/ · 双矿九杀固化）

预注册判定：PASS = 任务指控集全部转绿且无新失败（外壳终审亲测，不采信 Agent 自述）
任务集即数据：bench/tasks/*/task.json（含上游 gold_patch 与刀口对比注记）；
复验在 bench/.work 的快照副本上跑，原数据零接触；复验杀不进病历库（防重复挂号）。
复验成绩持久化在 bench/.work/results.json（方差史），报表从持久层重建。

## 本轮（verify · 2026-12-24 23:25）

| 任务 | 集成度 | 说明 |
|---|---|---|
| humanize-295 | OK | 2 指控全命中 |
| humanize-329 | OK | 6 指控全命中 |
| humanize-354 | OK | 5 指控全命中 |
| humanize-392 | OK | 2 指控全命中 |
| humanize-479 | OK | 3 指控全命中 |
| moreit-allunique | OK | 1 指控全命中 |
| moreit-c629 | OK | 2 指控全命中 |
| moreit-chunked | OK | 2 指控全命中 |
| moreit-peekable | OK | 1 指控全命中 |
| moreit-replace | OK | 2 指控全命中 |
| parse-223 | OK | 1 指控全命中 |
| parse-227 | OK | 1 指控全命中 |
| parse-257 | OK | 4 指控全命中 |
| parse-267 | OK | 1 指控全命中 |
| parse-275 | OK | 30 指控全命中 |
| parse-ampm | OK | 1 指控全命中 |
| pathspec-doublestar | OK | 1 指控全命中 |
| pathspec-starrun | OK | 1 指控全命中 |
| slugify-149 | OK | 1 指控全命中 |
| slugify-194 | OK | 1 指控全命中 |
| slugify-196 | OK | 1 指控全命中 |
| sqlparse-332 | OK | 1 指控全命中 |
| sqlparse-809 | OK | 1 指控全命中 |
| sqlparse-826 | OK | 2 指控全命中 |
| sqlparse-ctas | OK | 1 指控全命中 |
| sqlparse-escape | OK | 2 指控全命中 |
| tabulate-241 | OK | 1 指控全命中 |
| tabulate-408 | OK | 3 指控全命中 |
| tabulate-align | OK | 4 指控全命中 |
| tomlkit-539 | OK | 3 指控全命中 |
| tomlkit-610 | OK | 15 指控全命中 |
| tomlkit-642 | OK | 2 指控全命中 |
| tomlkit-695 | OK | 16 指控全命中 |
| tomlkit-732 | OK | 1 指控全命中 |

> 生成时间 2026-12-24 23:25 · 判定解读由人写（数据不说话，人说话）