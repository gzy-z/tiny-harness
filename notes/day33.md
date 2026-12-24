# Day 33 学习日报

日期：2026-12-24（第八矿 sqlparse 五杀 + 第五方言 xfailed + Agent 三靶收敛）

## 我今天学会了
1. **第五方言（xfailed 误判）**：sqlparse 终审输出 `65 passed, 2 xfailed`——
   **预期失败是合法绿态**，但 hunt 终审的裸子串 `"failed" not in vout` 撞上
   "xfailed" 判 FAIL(0红)。修法：判定接 is_green 正源（形态匹配 Day30 已治
   四族）——**同族漏网又双叒**：is_green 修形态时 grep 了 debug_agent 没扫
   prey_batch，Day25 军规（修 bug 要 grep 全部同族调用点）第 N 次实证
2. **平反的正确姿势**：state 恢复 `armed`（不是自定义标记——kill 只认 armed；
   第六矿平反先走 --arm 重装自然回 armed，这次目录已全在直接改 armed 省
   网络但差点绕弯——平反动作要对齐 kill 的准入判定）
3. **零成本复验也是战果**：冤案平反后重杀 0 tokens——上轮修复残留工作区、
   第 0 轮亲测全绿早退。终审 PASS 依据是外壳亲测（不是 Agent 自述）✓ 合法；
   账目按两轮合计 42,538 诚实修正
4. **Agent 自评闭环**：问 Agent"你有什么缺点"→ 它挖出 pytest.ini 覆盖缺口
   （护甲的缝）→ 暴露三个行为缺点（调研不收敛/子预算/无人值守死锁）→
   三靶护栏（通用收敛/子 Agent 推把/UNATTENDED 静默拒）→ 复问收敛出完整
   答案（48k 耗尽打捞 → 33k 结构化自评，含"依赖外部护栏才停止"的行为学
   自我描述）——**改进依据来自被改进者的自评**
5. **agent.py main 化**：__main__ 守卫对齐 debug_agent（import 安全）+
   UnboundLocal 坑（global show_thinking）+ EOF 优雅退场——工程惯例补课

## 数据
- **第八矿 sqlparse 五杀全 PASS**：n=24→**29**（八矿）· 本矿 215,329 tokens
  （53ff44b53e 按两轮合计 42,538 计）
- **字不差 4→9 例**（111b35cffc `.upper() == 'AS'` 同一行——第九例）+ 同构 4
- 矿机第八修：hunt 终审接 is_green 正源（第五方言 xfailed）
- Agent 三靶：收敛护栏三处 + 无人值守 + main 化（复跑实测收敛验证）· 哨兵 127
- 第八矿静态化：bench 24→29 条（verify 全 OK）
- 卡库 24→**29**（语义检索重启还差 21）

## 明日菜单（Day 34）
① 第九矿（卡库冲 50）② 博客四链接 ③ 简历占位符


## 深夜加场：第九矿 tomlkit（Day33 深夜）

- **五杀 4/5 首见矿内 FAIL**：n=29→**33/34** · 四杀 201,763 tokens
- 装弹三事故三修（照记）：仓库搬迁（sdispater→python-poetry，API 跟重定向）/
  **SKIP_DIRS examples 任意级匹配误伤 tests/examples/ fixture**（收窄为根级——
  分诊闸兜底工作 ✓ 判定器无罪，瘦身清单误伤）/ **hunt.log 自啄**（上轮残留 →
  补枪被 git 干净检查拦成 0 token 秒退假战果 → 开枪前 unlink）
- **#732 FAIL 收案（复杂度墙——Agent 甜区边界首证）**：思考正确聚焦
  _render_dotted、正确复现 case 语义，但上游是 container.py 24 行容器重构
  ——12 圈×3 轮撑不下。**甜区实证：≤16 行一刀的精确修复**（四杀全部
  单刀 ≤22 行；24 行容器重构 FAIL）——卖 agent 的能力边界文档又一条实证
- 四杀刀口全同构（round 整数态/下划线 trivia/裸 CR 双路/CRLF 行列追踪）

- **#732 三杀定案（Day34 加时）**：160k tokens 全 FAIL——三层死因解剖：
  复杂度墙（24 行重构）→ 规划瘫痪（分段术治了一半）→ 读的节奏（12 圈
  11 圈在读，生成仅 1.4k~3.7k/轮）。铁律 5 扩成手术纪律（a 多雷串行 +
  b 大刀分段）+ 动笔护栏（给方法不给命令）。归档 complexity_wall_732.md，
  甜区边界入能力边界文档：**≤16 行一刀，>20 行重构不承诺**

- **token 口径 bug（Day34 加时）**：hunt 只记首轮消耗——多轮杀低报至 6 倍
  （#732 真账 291,787 vs 记账 47,178）。修正全轮累计 + state 校准 10 条。
  经济账诚实纪律的自我纠错（低报账目误导预算决策）
