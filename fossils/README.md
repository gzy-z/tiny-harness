# fossils/ — 化石区（历史代码归档，不参与运行）

学习期早期版本与一次性诊断脚本。移动前均已验证零引用（grep import 链）。

## Day32 整理批（从根目录移入）
- experiment_batch.py — 3×4 跑批对照生产脚本（Day20 升级版；实验数据在 notes/experiment_batch.md，README 引用该档案）
- probe_embeddings.py — #5 语义检索的 embedding 通道探针（中转站 404，负结果档案 notes/archives/casebook_semantic_search.md）
- diag_relay.py / diag_stream.py / diag_toolcall.py — 三连诊断（流式中继/分块/工具调用现场）
- _probe_worker.py / _verify_tmp_semantics.py — 一次性取证（worker 输出落盘 / tmp 语义验证）

## 学习期批次（早已在此）
day01_first_call.py 等各日首版 + maxsub.py 等练习件。
