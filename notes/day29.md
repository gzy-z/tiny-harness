# Day 29 学习日报

日期：2026-12-19（第六矿开采日 + 装弹四层病因连环修 + 五杀满贯——矿机在这天被 humanize 矿逼出了全部底牌）

## 我今天学会了
1. **src 布局的 sys.path 陷阱**：前四矿全是平铺布局（包在根目录），`python -m pytest` 的 cwd 进 sys.path 天然够得着。humanize 是 src 布局（包在 `<任务>/src/` 下）——cwd 够不着，collection error。修法：`_task_env` 注入 `PYTHONPATH=<任务>/src`（一处正源六个 subprocess 调用点全引用；无 src 目录的库零注入——平铺矿零影响）
2. **构建生成物不在 git 树**：`_version.py` 是 setuptools-scm 类工具**构建时**从 git tag 生成的——按树下载永远缺它，`__init__.py` 的 `from ._version import` 必炸。修法：`_patch_generated_versions` 扫 `__init__.py` 引用 `_version` 且文件缺失 → 写占位 0.0.0（进初始 commit 不算 Agent 刀口）
3. **git hunk 上下文 def 是邻居不是本体**：`@@ ... @@ def test_x` 显示的函数是 git funcname heuristic 的猜测——加 case 型 patch 的 case 塞在 `@parametrize([...])` **装饰器表达式**里，上下文 def 常显示成下方邻居（#479：case 进 test_naturaltime 表，提取出 test_naturaldelta_too_large_value_raises）。**行号到函数的归属，只有 AST 能给准话**（函数行域 = 装饰器起点 → 函数体终点）。v1 上下文 def + v2 AST 行域归属并集，#506 防线不破（验证过）
4. **冤案平反流程**：判定器自身 bug 造成的错判，修好后要手动清 state 的 `arm-fail-permanent`（"永久无效"不许程序自愈——只能人工平反，证据链先存档）
5. **换生态税的三层叠罗汉**（humanize 一矿交齐）：依赖税（freezegun）→ 布局税（src）→ 构建产物税（_version.py）→ 判定器税（溯源闸）。**换矿成本的大头从来不是矿本身，是生态方言**
6. **第六矿淘矿**：humanize 提交史 100 条大半是 i18n/.po 翻译贡献（不符合配方），淘出 5 条数学精度类真 bugfix + 2 备胎——**在一堆翻译文案里淘舍入进位 bug**
7. **第四例字不差**（#354）：`if denominator == 1` + `whole_number + numerator` 两行与上游完全相同。报表口径（grep 可复验）：字不差 4 + 准字不差 2（#329/#392）+ 同构 13

## 数据
- **第六矿 humanize 五杀全 PASS**：n=14→**19**（六矿满贯）· 卡库 19→**24** · 本矿 175,425 tokens
- 同构级分布：字不差 1（#354）+ 准字不差 2（#329/#392）+ 同构 2（#479/#295）
- 矿机本日五修：PYTHONPATH 正源（6 调用点）/_version 补全/溯源闸 v2（AST 行域）/arm 父版存档（.prey_parent_tests/）/**extract_failed ID 归一化**
- 哨兵 88→**92**（_task_env 三分支 + _patch_generated_versions 三分支 + 溯源 v2 三分支 + ID 归一化）
- 装弹诊断四层：freezegun 依赖税 → src 布局 → _version 构建产物 → 溯源闸错杀（前两层一次修、第三层复现台实锤、第四层两脉平反）
- 冤案 3 起平反（#479/#295 溯源错杀 + tabulate 双假 DRIFT 分隔符方言）+ 防线验证 1 起（#506 依然拦截）
- **bench 静态任务集 9→19 条**（第六矿 5 + 五矿补录 5，#194/#506 无效不进）：verify **19/19 OK**、基线零漂移
- 假雷排查 1 起：15 errors = pytest-benchmark 缺失（执行期 error 不进红集不碰分诊签名，两侧口径一致零影响——查过才许放过）
- **复杀重放 19/19 单轮零补枪**（821,642 tokens，均值 4.3 万/杀）：方差史轮次通过率 **44/46**；复杀 humanize-354 再打 `denominator == 1` 一字不差（稳定性非运气）；Agent 第 1 轮自检**自己看穿 15 ERROR 是 benchmark 插件环境问题**——诊断力与人类验尸同结论

## 【你写】
1. 四层病因里只有第四层（溯源闸）是判定器的病，前三层都是环境的病。环境病靠分诊闸拦截（禁止开炮），判定病靠什么拦？如果没有"验证判定器本身"的元测试，判定器的 bug 会怎么累积？
2. AST 行域归属（v2）和 hunk 上下文 def（v1）取并集是宽松侧设计——如果哪天上游修复把 case 加进 A 函数表、但指控红的是 B 函数（真顺路红），并集会放走它。这个风险该在哪一层兜底？（提示：bench 的全量终审看的是什么口径？）
3. ID 归一化冤案（tabulate 假 DRIFT）的"数量对称"信号（3 转绿 + 3 新红）——为什么对称性是"同一批红换马甲"的指纹？什么情况下会不对称（真漂移长什么样）？

## 明日菜单（Day 30）
① 复杀重放（bench --run 19 条全量复验方差账，约 60 万 tokens 可分批）② 【你写】清账（28 道攒 21 天，红字）③ 博客四链接
