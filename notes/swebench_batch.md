# 真实开源修复率（SWE-bench 配方·双矿：python-slugify + parse）

预注册判定：PASS = 装弹指控集全部转绿且无新失败（外壳终审亲测，不采信 Agent 自述）
每杀独立子进程（编辑准入疫苗每杀重置）；指控集与刀口全记录备查。

> 事故记录：首版装配只抓 .py，test_readme_examples 依赖的 README.md 缺失——
> 环境红混进指控集，4 发空包弹（~17 万 tokens 打空，判无效不计分）。
> 修复：全树抓取 + 装弹环境自检（FileNotFoundError/ModuleNotFoundError = 禁止开炮）。
> 事故二：#208/#203 六天"网络轮盘"实为 HTTP 422——上游 force-push 改写历史，SHA 已死。
> 错误分类漏了 404/422（永久失败）被当网络抖动重试。修复后矿脉已铲的判定秒出。
> 事故三：parse 矿六脉首装全判"父提交不犯这病"——实为 pytest 压根没跑起来
> （pyproject 注入 --cov 需本机没装的插件，零 FAILED 行被当"全绿"）。冤案平反：
> 修法=装弹环境修平（剥离 addopts）+ 引擎分诊（unrecognized arguments/no tests ran≠绿）+ 摘要尾巴入错误。
> python-slugify 矿定格 3/3（两主脉被上游铲除，样本量封顶）——
> 换矿第二脉 r1chardj0n3s/parse（零依赖纯 Python + 经典线性史，六脉同配方）。

| 猎 | issue / 病型 | tokens | 判定 | 备注 |
|---|---|---|---|---|
| h10-196 | #196 参数校验（bool 是 int 子类静默截断） | 33,860 | PASS | 刀口与上游同构；报错信息串变量（微型读串） |
| h11-194 | #194 错误路径原子性（半改列表） | 19,709 | PASS | 两阶段校验 vs 上游延迟落盘——同构异曲 |
| batch-243354893e | #149 特殊字符大写处理 | 26,864 | PASS | 刀口与人类一字不差（同一行同一刀） |
| batch-b0c9f0e2f5 | #227 零精度浮点解析（'1.' 被当 int） | 53,436 | PASS | 刀口同构：precision==0 时正则换 \d+（if 语句 vs 上游三元） |
| batch-ba6803d571 | #223 时间戳微秒精度丢失 | 37,536 | PASS | 刀口同构异曲：字符串补零替浮点乘法（[:6]ljust vs ljust[:6]，数学等价） |
| batch-4e2b93a87f | #257 纯时间结果丢时区偏移 | 41,798 | PASS | 刀口与人类一字不差（dt.time()→dt.timetz()，同一行同一词） |
| batch-bcf2f66197 | 大小写不敏感下 am/pm 与 Zulu 转换 | 43,633 | PASS | 刀口同构：strip().upper() 归一化 am 与 Zulu（tz and vs is not None and，语义等价） |
| batch-0f6e9e5fd0 | #267 大小写不敏感月份名归一化 | 23,652 | PASS | 刀口与人类一字不差（MONTHS_MAP[m.capitalize()]，第三例） |
| batch-bc1999b1eb | #275 时区感知结果可 pickle | 63,293 | PASS | 刀口同构异曲：__getinitargs__ 返回(分钟,name)（缓存分钟 vs timedelta 导出） |
| batch-e6a24aa6e0 | #241 管道符未转义（github/pipe 格式） | 53,793 | PASS | 刀口同构：同位置同转义映射 escape_map（内联 vs 上游常量，Agent 刀更小） |
| batch-8014ec6682 | github 表格对齐错误 | 47,302 | PASS | 刀口异曲同工：加 pipe 对齐线 vs 上游删格式换别名——同达 github=pipe 语义 |
| batch-3aa568c669 | #408 asciidoc 输出尾空白 | 46,830 | PASS | 刀口同构窄版：主出口 rstrip 一刀 vs 上游 4 出口全堵——终审三指控全绿证一刀足够 |
| batch-7ff6529d39 | terminal star run d/*** 需后代目录 | 48,436 | PASS | 刀口同构：同一函数 _collapse_star_runs 同一调用点（Agent 独立撞名） |
| batch-a7478f499c | trailing 双星反斜杠模式判无效 | 244,026 | PASS | 刀口同构：同一行同一条件 **\ and i<end（fail-test 方向引导实弹首战） |
| batch-318888db38 | #479 远未来日期 OverflowError | 17,501 | PASS |  1 file changed, 1 insertion(+), 2 deletions(-) |
| batch-392aef707c | #295 naturaldelta 截断不四舍五入 | 50,843 | PASS |  1 file changed, 3 insertions(+) |
| batch-984526c024 | #392 intcomma 大整数溢出 | 28,499 | PASS |  1 file changed, 4 insertions(+), 3 deletions(-) |
| batch-08cf2c3026 | #354 fractional 退化为 0/1 输出 | 33,942 | PASS |  1 file changed, 2 insertions(+), 2 deletions(-) |
| batch-823ad6096e | #329 naturalsize 单位边界舍入进位 | 44,640 | PASS |  1 file changed, 4 insertions(+) |
| batch-c629214760 | numeric_range 超 maxsize 相等与哈希 | 126,059 | PASS |  1 file changed, 3 insertions(+), 3 deletions(-) |
| batch-fbd55137fe | chunked_even chunk size 校验 | 39,558 | PASS |  1 file changed, 5 insertions(+) |
| batch-af341af7fd | replace() 空迭代器泄 padding | 49,864 | PASS |  1 file changed, 1 insertion(+), 1 deletion(-) |
| batch-71e070b35d | all_unique falsey key | 18,636 | PASS |  1 file changed, 1 insertion(+), 1 deletion(-) |
| batch-e6ce1b0f65 | peekable 负 step 切片边界 | 46,160 | PASS |  1 file changed, 8 insertions(+), 1 deletion(-) |
| batch-f66d12c245 | #332 点分名超两段 get_real_name | 72,458 | PASS |  1 file changed, 8 insertions(+), 1 deletion(-) |
| batch-111b35cffc | CREATE TABLE AS 小写 as 漏函数分组 | 35,912 | PASS |  1 file changed, 1 insertion(+), 1 deletion(-) |
| batch-5ca50a2ee9 | #826 BEGIN TRANSACTION 分割 | 142,424 | PASS |  1 file changed, 8 insertions(+), 3 deletions(-) |
| batch-1a3bfbd50b | #809 BEGIN...END 内分号误分割 | 207,189 | PASS |  1 file changed, 7 insertions(+), 2 deletions(-) |
| batch-53ff44b53e | 输出格式化器反斜杠未转义 | 42,538 | PASS | 刀口 1 file +4/-2；两轮合计（上轮杀+本轮零成本复验——xfailed 冤案平反） |
| batch-dee4dccd45 | #695 Float 无位数取整整数 | 173,374 | PASS |  1 file changed, 7 insertions(+), 1 deletion(-) |
| batch-f466807e25 | #610 整数下划线字符串保留 | 158,090 | PASS |  1 file changed, 16 insertions(+) |
| batch-096148f894 | #539 多行串裸回车转义拒绝 | 293,196 | PASS |  2 files changed, 21 insertions(+), 1 deletion(-) |
| batch-87fc86a8d1 | #732 删内联表嵌套点键后无效 TOML | 2,050,000 | FAIL(5红) | 七杀 2.0M 定案 FAIL：四杀零写→熔断恢复→31 行正确结构未收口（行为革命归因链归档 complexity_wall_732.md） |
| batch-c07c0c15c4 | #642 CRLF 混合换行行列表报错 | 151,581 | PASS |  1 file changed, 22 insertions(+), 8 deletions(-) |
| batch-be3b7a68d0 | 换行分割二次型 DoS | 67,547 | PASS |  1 file changed, 64 insertions(+), 30 deletions(-) |
| batch-3512a9d869 | 畸形分组输入格式化崩 | 125,722 | PASS |  2 files changed, 5 insertions(+), 4 deletions(-) |
| batch-bb3c50a52d | PHP 输出美元符未转义 CVE | 41,272 | PASS |  1 file changed, 3 insertions(+), 1 deletion(-) |
| batch-20caed8316 | CLI 格式错时截断文件 | 62,494 | PASS |  1 file changed, 13 insertions(+), 8 deletions(-) |
| batch-759ca3f2ba | #744 数字后非 TOML 空白拒绝 | 63,396 | PASS |  1 file changed, 6 insertions(+) |
| batch-cb9cb4c4a4 | #726 dumps 写 str 子类底层字符 | 63,699 | PASS |  1 file changed, 4 insertions(+), 2 deletions(-) |
| batch-f91f20ca95 | #694 点键后乱序表头 | 425,916 | FAIL(1红) |  1 file changed, 6 insertions(+), 1 deletion(-) |
| batch-d41d237103 | #631 表数组切片赋值序列化 | 66,423 | PASS |  1 file changed, 24 insertions(+), 1 deletion(-) |
| batch-55d07680ca | 乱序表更新丢 sibling | 391,412 | FAIL(12红) | 无改动 |
| batch-29c31d2d08 | 表数组间隔的乱序超表排序 | 332,958 | PASS |  1 file changed, 1 insertion(+), 1 deletion(-) |
| batch-1c551e5d2e | Container/Table 缺 __deepcopy__ | 442,853 | FAIL(1红) | 无改动 |
| batch-67fcf64047 | #1308 bucket falsey validator | 16,407 | PASS |  1 file changed, 1 insertion(+), 1 deletion(-) |

**真实修复率：42/46**（含手工两杀）

> 生成时间 2026-12-26 04:28 · 判定解读由人写（数据不说话，人说话）
| batch-be3b7a68d0 | 换行分割二次型 DoS | 67,547 | PASS | 刀口同构：二次型 DoS 修法（64 行重构型——性能 bug 走独立判定） |
| batch-3512a9d869 | 畸形分组输入格式化崩 | 125,722 | PASS | 刀口同构：畸形分组容错（9 行） |
| batch-bb3c50a52d | PHP 输出美元符未转义 CVE | 41,272 | PASS | 刀口同构：美元符转义入 escape 映射（4 行） |
| batch-20caed8316 | CLI 格式错时截断文件 | 62,494 | PASS | 刀口同构：格式错先读后写防截断（18 行） |
| batch-759ca3f2ba | #744 数字后非 TOML 空白拒绝 | 63,396 | PASS | 刀口同构异曲：isspace 提前拒 vs 上游 strip 比较（语义等价） |
| batch-cb9cb4c4a4 | #726 dumps 写 str 子类底层字符 | 63,699 | PASS | 刀口与人类一字不差（str.__str__ 解箱——第十例） |
| batch-f91f20ca95 | #694 点键后乱序表头 | 425,916 | FAIL(1红) | FAIL(1红) 复杂度墙第二梯队：乱序表族 426k |
| batch-d41d237103 | #631 表数组切片赋值序列化 | 66,423 | PASS | 刀口同构：AoT 切片赋值序列化（24 行） |
| batch-55d07680ca | 乱序表更新丢 sibling | 391,412 | FAIL(12红) | FAIL(12红) 复杂度墙第二梯队：sibling 保留 391k |
| batch-29c31d2d08 | 表数组间隔的乱序超表排序 | 332,958 | PASS | 刀口与人类一字不差（isinstance 2 行全同——第十一例） |
| batch-1c551e5d2e | Container/Table 缺 __deepcopy__ | 442,853 | FAIL(1红) | FAIL(1红) 复杂度墙第二梯队：__deepcopy__ 443k |
| batch-67fcf64047 | #1308 bucket falsey validator | 16,407 | PASS | 刀口与人类一字不差（is None 三元同代码——第十二例） |
