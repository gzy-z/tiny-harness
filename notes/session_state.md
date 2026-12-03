# 战局存档 · Day 23 收官（2026-12-03 深夜）

> 用途：跨会话续档。新会话打开先读这份——当前在哪、什么在跑、欠什么、下一步。

## 当前位置

- **进度**：Day 23 完结。核心系统全齐 + 求职材料齐 + C 菜（收购者路线）第一格血条打通
- **战绩**：十二杀（9 靶场 + **3 真实开源全同构**——python-slugify #196/#194/#149，#149 刀口与人类一字不差）
- **真实修复率 3/3**（notes/swebench_batch.md，README 已写入）
- **工程**：58 哨兵 · 反幻觉疫苗×2（编辑准入+失败附现场）· 通道级容错 · 跑批框架×2（experiment_batch / prey_batch）
- **材料**：简历定稿（E:\桌面\AI\郭紫盈_简历.docx，仓库外）· 博文×2 · 视频×2 · day01~day23 日报全

## 正在跑的后台任务

- **自动装弹机**（exec_17764d83 / auto_arm.py）：每 4 分钟试装 #208/#203，最多 15 轮
- 它装上后 → 跑 `.venv\Scripts\python prey_batch.py --kill` 收两杀 → 凑 5 样本
- 若 90 分钟没抓到窗口 → 明天任意时间重跑 `--arm` 续（断点续跑，已抓不丢）

## 欠账清单（按优先级）

1. **用户作业**：16 道【你写】（day17~day23 各两道）+ LeetCode 盲写——重灾区，攒了一周
2. **push 尾款**：~6 个 commit 在本地（GitHub 主域断断续续，api 域通主域断；窗口开了就 push）
3. 病例卡接飞轮：红测试模式不归档病例卡（十/十一/十二杀的战果没进 notes/bugcases/）
4. 简历第六 bullet 升级候选：3/3 入简历
5. 博客三动笔：素材全齐（四层反转 + 三杀实战 + 空包弹事故）

## Day 24 菜单

① 收两杀（装弹机通知到了就 --kill）② 病例卡接飞轮（~10 行）③ 博客三《我的实验方法翻了我的实验的车》④ 【你写】清账 + 盲写 ⑤ cs_basics 自哺第 3 节起

## 关键路径速查

- 战报表：notes/swebench_batch.md · 实验全记录：notes/experiment_batch.md
- 猎物仓：E:\桌面\AI\prey_batch\（state.json = 进度）· 外来猎物手工作品：E:\桌面\AI\prey\
- 简历区：E:\桌面\AI\resume_build\（build_resume.py + 照片，仓库外防泄漏）
- 弹药库：notes/resume_project.md（bullets+追问弹药）· notes/talking_points.md（gitignored）
