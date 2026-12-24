# 静态任务集复验（bench/ · 双矿九杀固化）

预注册判定：PASS = 任务指控集全部转绿且无新失败（外壳终审亲测，不采信 Agent 自述）
任务集即数据：bench/tasks/*/task.json（含上游 gold_patch 与刀口对比注记）；
复验在 bench/.work 的快照副本上跑，原数据零接触；复验杀不进病历库（防重复挂号）。
复验成绩持久化在 bench/.work/results.json（方差史），报表从持久层重建。

## 本轮（run · 2026-12-22 03:05）

| 任务 | issue | 复验史（tokens · 判定 · 刀口） | 任务级 |
|---|---|---|---|
| humanize-295 | #295 naturaldelta 截断不四舍五入 | 49,631 · PASS ·  1 file changed, 3 insertions(+)；43,428 · PASS ·  1 file changed, 3 insertions(+)；49,983 · PASS ·  1 file changed, 1 insertion(+) | PASS |
| humanize-329 | #329 naturalsize 单位边界舍入进位 | 45,326 · PASS ·  1 file changed, 8 insertions(+)；49,550 · PASS ·  1 file changed, 7 insertions(+), 1 deletion(-)；45,205 · PASS ·  1 file changed, 5 insertions(+), 1 deletion(-) | PASS |
| humanize-354 | #354 fractional 退化为 0/1 输出 | 40,109 · PASS ·  1 file changed, 4 insertions(+), 3 deletions(-)；48,753 · PASS ·  1 file changed, 4 insertions(+), 3 deletions(-)；38,974 · PASS ·  1 file changed, 3 insertions(+), 3 deletions(-) | PASS |
| humanize-392 | #392 intcomma 大整数溢出 | 37,034 · PASS ·  1 file changed, 4 insertions(+), 3 deletions(-)；38,208 · PASS ·  1 file changed, 2 insertions(+)；48,514 · PASS ·  1 file changed, 1 insertion(+), 2 deletions(-) | PASS |
| humanize-479 | #479 远未来日期 OverflowError | 54,395 · PASS ·  1 file changed, 1 insertion(+), 2 deletions(-)；47,298 · PASS ·  1 file changed, 1 insertion(+), 2 deletions(-)；35,687 · PASS ·  1 file changed, 5 insertions(+), 2 deletions(-) | PASS |
| moreit-allunique | all_unique falsey key | 27,647 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| moreit-c629 | numeric_range 超 maxsize 相等与哈希 | 56,295 · PASS ·  1 file changed, 7 insertions(+), 3 deletions(-) | PASS |
| moreit-chunked | chunked_even chunk size 校验 | 32,896 · PASS ·  1 file changed, 5 insertions(+) | PASS |
| moreit-peekable | peekable 负 step 切片边界 | 46,853 · PASS ·  1 file changed, 8 insertions(+), 1 deletion(-) | PASS |
| moreit-replace | replace() 空迭代器泄 padding | 48,491 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| parse-223 | #223 时间戳微秒精度丢失 | 39,946 · PASS · 1 file changed, 2 insertions(+), 1 deletion(-)；36,950 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；32,206 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；22,277 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| parse-227 | #227 零精度浮点解析（'1.' 被当 int） | 43,867 · FAIL(1红) · 无改动；39,949 · FAIL(1红) · 无改动；41,970 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；48,039 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；48,227 · PASS ·  1 file changed, 8 insertions(+), 2 deletions(-)；51,208 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；45,256 · PASS ·  1 file changed, 5 insertions(+), 1 deletion(-)；44,352 · PASS ·  1 file changed, 9 insertions(+), 2 deletions(-)；50,744 · PASS ·  1 file changed, 5 insertions(+), 2 deletions(-)；41,686 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；50,739 · PASS ·  1 file changed, 5 insertions(+), 1 deletion(-)；47,667 · PASS ·  1 file changed, 3 insertions(+), 2 deletions(-)；47,867 · PASS ·  1 file changed, 4 insertions(+), 1 deletion(-)；43,682 · PASS ·  1 file changed, 3 insertions(+), 2 deletions(-)；60,357 · PASS ·  1 file changed, 4 insertions(+), 1 deletion(-)；49,304 · PASS ·  1 file changed, 5 insertions(+), 1 deletion(-)；52,662 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| parse-257 | #257 纯时间结果丢时区偏移 | 47,085 · PASS · 1 file changed, 1 insertion(+), 1 deletion(-)；51,167 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；46,952 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；47,336 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| parse-267 | #267 大小写不敏感月份名归一化 | 37,995 · PASS · 1 file changed, 4 insertions(+), 1 deletion(-)；31,657 · PASS · 1 file changed, 1 insertion(+), 1 deletion(-)；32,531 · PASS ·  1 file changed, 2 insertions(+), 1 deletion(-)；32,543 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；18,944 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；49,085 · PASS ·  1 file changed, 3 insertions(+), 1 deletion(-)；38,934 · PASS ·  1 file changed, 3 insertions(+), 1 deletion(-)；27,128 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| parse-275 | #275 时区感知结果可 pickle | 54,932 · PASS · 1 file changed, 9 insertions(+)；48,891 · PASS ·  1 file changed, 3 insertions(+)；50,548 · PASS ·  1 file changed, 3 insertions(+)；49,301 · PASS ·  1 file changed, 4 insertions(+) | PASS |
| parse-ampm | 大小写不敏感下 am/pm 与 Zulu 转换 | 42,177 · PASS · 1 file changed, 2 insertions(+), 2 deletions(-)；45,006 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；52,152 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；51,017 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；42,951 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；56,931 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-) | PASS |
| pathspec-doublestar | trailing 双星反斜杠模式判无效 | 51,442 · PASS ·  1 file changed, 7 insertions(+)；61,511 · PASS ·  1 file changed, 3 insertions(+), 2 deletions(-)；52,995 · FAIL(8红) · 无改动；49,256 · FAIL(3红) ·  1 file changed, 2 insertions(+), 8 deletions(-)；48,803 · FAIL(8红) · 无改动；51,936 · FAIL(8红) · 无改动 | PASS |
| pathspec-starrun | terminal star run d/*** 需后代目录 | 48,593 · PASS ·  1 file changed, 4 insertions(+), 3 deletions(-)；47,977 · PASS ·  1 file changed, 6 insertions(+), 3 deletions(-)；56,108 · PASS ·  1 file changed, 4 insertions(+), 3 deletions(-) | PASS |
| slugify-149 | #149 特殊字符大写处理 | 19,170 · PASS · 1 file changed, 1 deletion(-)；24,891 · PASS ·  1 file changed, 1 deletion(-)；38,787 · PASS ·  1 file changed, 1 deletion(-)；29,016 · PASS ·  1 file changed, 1 deletion(-)；23,210 · PASS ·  1 file changed, 1 deletion(-) | PASS |
| slugify-194 | #194 错误路径原子性（半改列表） | 18,146 · PASS · 1 file changed, 4 insertions(+)；20,246 · PASS ·  1 file changed, 5 insertions(+)；34,217 · PASS ·  1 file changed, 9 insertions(+), 2 deletions(-)；21,479 · PASS ·  1 file changed, 6 insertions(+)；12,725 · PASS ·  1 file changed, 8 insertions(+), 2 deletions(-) | PASS |
| slugify-196 | #196 参数校验（bool 是 int 子类静默截断） | 37,014 · PASS · 1 file changed, 4 insertions(+)；37,816 · PASS ·  1 file changed, 4 insertions(+)；42,363 · PASS ·  1 file changed, 4 insertions(+)；38,010 · PASS ·  1 file changed, 4 insertions(+) | PASS |
| tabulate-241 | #241 管道符未转义（github/pipe 格式） | 56,017 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；52,807 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；29,859 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-) | PASS |
| tabulate-408 | #408 asciidoc 输出尾空白 | 46,740 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；45,037 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-)；46,063 · PASS ·  1 file changed, 1 insertion(+), 1 deletion(-) | PASS |
| tabulate-align | github 表格对齐错误 | 42,076 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；48,610 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-)；42,950 · PASS ·  1 file changed, 2 insertions(+), 2 deletions(-) | PASS |

**任务级判定：24/24**（预注册：任一轮指控全绿且无新失败即任务 PASS——含自动补枪）
**轮次通过率：89/95**（每轮独立计——方差不许被任务级数字吃掉）


> 生成时间 2026-12-22 03:05 · 判定解读由人写（数据不说话，人说话）