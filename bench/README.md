# bench/ — 静态任务集（B 菜交付物）

双矿九杀矿脉的离线固化：**clone 即跑、不依赖 GitHub 窗口、n 复验随时开**。

## 任务集即数据

`tasks/<id>/task.json` 是唯一任务源（跑台数据驱动，无硬编码清单），每个任务含：

- `repo` / `fix_sha` / `parent_sha` / `issue` — 矿脉溯源
- `tests` — 指控书（来自上游修复提交的测试文件）
- `accusations` — 指控集（父提交上必须红的测试 id，装弹时验雷记录）
- `gold_patch` — 上游人类的源码修法（刀口对比用，**不在猎杀目录里**——防看答案做题）
- `knife_note` — 首杀刀口 vs 上游的对比结论
- `exported_from` — 装弹态快照的 git 出处（git archive 导出）

`tasks/<id>/repo/` 是装弹态快照：父提交病体 + 指控书 + 环境修平（addopts 已剥离——
猎场里病必须是测试失败的唯一原因）。

## 用法

```bash
.venv\Scripts\python bench\run.py --verify        # 数据集体检：快照必须红、指控集必须命中
.venv\Scripts\python bench\run.py --run           # 复验猎杀全部 9 任务（快照副本上跑，原数据零接触）
.venv\Scripts\python bench\run.py --run parse-267 # 复验单个任务
```

预注册判定（与 prey_batch 同一条）：**PASS = 任务指控集全部转绿且无新失败**（外壳终审亲跑 pytest，不采信 Agent 自述）。

## 边界

- 复验杀**不进病历库**（`TINYHARNESS_NO_CASEBOOK=1` 门）——同一 bug 一张卡，病历库是复诊库不是战绩账本
- 复验在 `bench/.work/` 的快照副本上跑（gitignored），任务集原件只读
- `build_manifests.py` 是一次性建集脚本（含九任务溯源登记），数据集建成后仅存档用

## 首轮验收（Day 25）

- `--verify`：数据集成度 **9/9**（快照全红、指控集分毫不差）
- `--run parse-267`：端到端 PASS（37,995 tokens，快照副本，病历库零污染）
- 复验方差发现：同任务两轮取了**两种正统修法**（首轮 `m.capitalize()` 与上游一字不差；
  复轮自建 `MONTHS_MAP_CI` 归一查表）——满足同一契约的修法不唯一，评测判绿不判"标准答案"
