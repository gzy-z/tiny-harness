# 战局存档 · Day 25 终局（2026-12-15 补账）

> 用途：跨会话续档。新会话打开先读这份——当前在哪、什么在跑、欠什么、下一步。

## 当前位置

- **进度**：Day 25 完结。A 菜换矿满贯（**双矿真实修复率 9/9**）+ **B 菜静态任务集同日交付**（`bench/`：九杀固化、clone 即跑、verify 9/9、复验 9/10 轮——parse-227 一轮方差失败）
- **刀口成色**：**三例与人类一字不差**（#149 / #257 `dt.time()`→`dt.timetz()` / #267 `MONTHS_MAP[m.capitalize()]`），#223/#275 同构异曲，其余同构——9 刀全部命中人类修法
- **parse 矿六杀**：#227/#223/#257/#267/am-pm/#275 全 PASS（53k/38k/42k/44k/24k/63k tokens）
- **事故账**：事故三（装弹验雷引擎分诊）+ 事故四（run_pytest 丢 stderr + `.pytest.ini` 带点逃过修平）已根修——**is_green 家族教训第三次复发，修 bug 要 grep 全部同族调用点**
- **工程**：59 哨兵绿 · 病历库 **14 张卡**（飞轮跨矿零漏归档，#223 处方为真写到 IEEE-754 根因层）· 矿机多仓化（任务三元组 + 断点续跑实战验证）
- **工作区**：README 9/9 + day25 + 存档 + 报表待 commit

## 欠账清单（按优先级）

1. **用户作业**：20 道【你写】（day17~day25 各两道）+ LeetCode 盲写——攒 9 天，重灾区
2. **README 三循环第三环**：博客三掘金链接用户还没贴 → 贴了就补
3. bench 全量复验一轮（攒方差数据，9 任务约 30 分钟）
4. 简历第六 bullet 升级：9/9 + 一字不差×3
5. 小 wart：病例卡处方行重复两遍（_archive_kill 模板尾部重复，无害待顺手修）

## Day 26 候选菜

① 博客四动笔（素材爆仓）② 【你写】清账 ③ 简历第六 bullet ④ bench 全量复验攒方差 ⑤ 第三矿勘察

## 关键路径速查

- 战报表：notes/swebench_batch.md（9/9 + 两起事故复盘）· 实验全记录：notes/experiment_batch.md
- 病历库：notes/bugcases/（14 张卡）· 猎物仓：E:\桌面\AI\prey_batch\（parse 六尸 + state.json）· 外来猎物：E:\桌面\AI\prey\
- 简历区：E:\桌面\AI\resume_build\（build_resume.py，仓库外防泄漏）· 弹药库：notes/resume_project.md
