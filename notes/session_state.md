# 战局存档 · Day 25 收官（2026-12-10）

> 用途：跨会话续档。新会话打开先读这份——当前在哪、什么在跑、欠什么、下一步。

## 当前位置

- **进度**：Day 25 完结。A 菜换矿达成——**双矿真实修复率 6/6**（python-slugify 3/3 + parse 3/3）
- **刀口成色**：两例与人类**一字不差**（slugify #149 / parse #257 `dt.time()`→`dt.timetz()`），#223 同构异曲，#227 同构
- **parse 矿**：三杀 #227/#223/#257 全 PASS（53k/38k/42k）；**剩余三脉待装**（bcf2f66197 am/pm大小写、0f6e9e5fd0 月份名、bc1999b1eb pickle——state 已平反/无记录，网络窗口开就 `--arm` 续）
- **事故账**：事故三（装弹验雷引擎分诊：pytest 没跑起来≠绿）+ 事故四（run_pytest 丢 stderr + `.pytest.ini` 带点逃过修平名单）都已根修——**is_green 家族教训第三次复发，修 bug 要 grep 全部同族调用点**
- **工程**：59 哨兵绿 · 病历库 **12 张卡**（飞轮跨矿复用，#223 处方为真）· 矿机多仓化（任务三元组）
- **工作区**：本存档 + day25 + README + 报表待 commit（见下）

## 欠账清单（按优先级）

1. **用户作业**：20 道【你写】（day17~day25 各两道）+ LeetCode 盲写——攒 9 天，重灾区
2. **README 三循环第三环**：博客三掘金链接用户还没贴 → 贴了就补
3. 剩余三脉装弹+猎杀（等 GitHub 网络窗口，`--arm` 即续）→ 双矿 n=6 扩到 9
4. B 菜静态任务集：双矿配方固化（挖到的矿当原料）
5. 简历第六 bullet 升级：6/6 + 一字不差×2
6. 小 wart：病例卡处方行重复两遍（_archive_kill 模板尾部重复，无害待顺手修）

## Day 26 候选菜

① `--arm` 收三脉（窗口开就跑）→ 猎杀凑 9 样本 ② B 菜静态任务集 ③ 博客四（双矿 6/6 + "修了三遍才叫干净"）④ 【你写】清账 ⑤ 简历 bullet

## 关键路径速查

- 战报表：notes/swebench_batch.md（6/6 + 三起事故复盘）· 实验全记录：notes/experiment_batch.md
- 病历库：notes/bugcases/（12 张卡）· 猎物仓：E:\桌面\AI\prey_batch\（parse 三尸 + state.json）· 外来猎物：E:\桌面\AI\prey\
- 简历区：E:\桌面\AI\resume_build\（build_resume.py，仓库外防泄漏）· 弹药库：notes/resume_project.md
