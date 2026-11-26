# 简历 · 项目经历段（终稿 v1）

> tiny-harness —— 从零自研 LLM Agent 平台（14 天 · 无框架）
> GitHub: github.com/gzy-z/tiny-harness ｜ 博文: juejin.cn/post/7696343485905666067 ｜ 演示: bilibili.com/video/BV1Ezp16XEBw
>
> 14 天从零自研 LLM Agent 平台：RAG 长期记忆、MCP 动态工具挂载、子 Agent、自建评测集，21 测试哨兵
>
> - 设计上下文管理三板斧（结果截断 / 整轮驱逐 / LLM 自压缩），单任务 token 消耗降低 84%
> - 实现零依赖 RAG 长期记忆（BM25 + 指纹感知缓存），Agent 获得跨会话记忆与可溯源回答
> - 实现 MCP 双面工程（服务器 + 客户端），外部工具动态挂载、即插即用
> - 开发 Web 界面（FastAPI + SSE），思考与回答字级流式渲染，MCP 工具可在线演示
> - 自建评测集（机器裁判 / 跑批统计 / 故障注入 A/B），30% 故障注入下防御层成功率 27% → 100%
> - 自研调试 Agent（SWE-agent 迷你版）：红测试进、绿测试出——Agent 自主定位、最小修改、自跑全量回归，外壳终审不采信模型自述；已独立完成 2 次真实修复（含无线索的逻辑型 bug）

## 每条 bullet 背后的追问弹药（面试自用，不进简历）

1. 三板斧 → 8513→1394 的故事；为什么保头砍尾；连体婴（user 边界下刀）
2. RAG → embedding 404 排雷、BM25 三直觉、涌现的写入端、幻觉持久化（2025 病例）
3. MCP → 三步协议、stdio 死锁（DEVNULL 一针两病）、组合根、lambda 默认参数语法坑
4. Web UI → on_event/on_chunk 控制反转、悬空复读（tool 后无 assistant 的协议违规）、SSE 半包
5. 评测 → 方差七连跑（33→-30→58）、黑匣子验尸冤案（出题人错）、病毒注在防线外、A/B 定价
6. 调试 Agent → 首杀（docstring 与实现落差）+ 二杀（哨兵初值 0，无线索版纯推理）；信测试不信注释（识破过期 bug 注释）；双套件陷阱自己识破（21 绿 ≠ 靶场绿）；安全带拦下未 commit 开工

## 技能清单（待排档：熟练/熟悉/了解）

- 候选：Python / OpenAI 兼容 API / FastAPI / MCP / BM25·RAG / git / pytest / SSE 流式 / asyncio / LeetCode（在刷）
