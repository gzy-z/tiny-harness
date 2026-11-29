"""experiment_batch.py — 跑批对照：单跑是抽签（六发三结论的教训）

军规出处：eval.py day10——"单次数字=抽签，跑批才有统计意义"。
我们违反自己的军规发了博客，今天补课。

设计（Day20 升级版：成本 × 质量二维对账）：
- 三条件 × 4 跑：无注入 / 对症处方 / 同族处方（B 全文已被三刀消灭，不再测）
- 卡库钉死：每条件独立目录（tmp_batch/，gitignored 仿 tmp_eval 惯例），
  跑间清掉新归档卡——库不漂移；真库 notes/bugcases 全程不被碰
- 靶场重装：每跑 git checkout -- worker.py（committed 状态必须是装弹态）
- 质量裁判：每跑后 runner 亲自验收 worker 行为——不采信 Agent 跑过的测试
  （全量哨兵不含 worker，手术型 Agent 的验证对猎物是空转——Day20 发现的裁判空洞）。
  删雷假装修（提示词禁了但没裁判）也会被"雷痕齐全"检查抓出来
- 刀口面积：git diff --stat worker.py（漫游型有顺手改无关代码的前科）
- 预注册判定：条件间中位数差 >50% 且爆表率差 ≥2 弹；爆表线 30,000
  （六发数据的干净分界：手术带 ≤19k / 漫游带 ≥37k）

用法：.venv\\Scripts\\python experiment_batch.py   （约 40~60 分钟，可挂着）
中途看战况：type tmp_batch\\experiment_batch.md   （跑期间报表在 tmp，收官才拷进 notes/）
"""

import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import debug_agent  # noqa: E402

N_RUNS = 4                 # 每条件跑几次
BLOWUP_LINE = 30_000       # 爆表线：漫游带下界
TMP = ROOT / "tmp_batch"
REPORT_DURING_RUN = TMP / "experiment_batch.md"   # 跑期间写 tmp（ignored）——写 notes/ 会踩 watch_mode 内部安全带（首版实锤）
REPORT_FINAL = ROOT / "notes/experiment_batch.md"  # 收官才拷进真库
TOKEN_RE = re.compile(r"消耗 (\d+) tokens（发送 (\d+) / 生成 (\d+)")

# 条件 -> 钉死的卡库（从真库/流放地拷进 tmp_batch/<条件名>/）
CONDITIONS = {
    "无注入": [],
    "对症处方": [ROOT / "notes/bugcases_exile/BC11281635_ValueError.md"],
    "同族处方": [ROOT / f"notes/bugcases/BC{x}_ValueError.md" for x in
               ("11271734", "11271739", "11281552")],
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def setup_condition(name, card_paths):
    """卡库钉死：独立目录 + 只放该条件的卡。真库一个字不碰。"""
    d = TMP / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for p in card_paths:
        shutil.copy(p, d / p.name)
    debug_agent.CASEBOOK = d                 # 分诊器指向实验库（模块常量改道）
    return d


def quality_judge():
    """机器裁判：亲眼验收，不采信 Agent 自报（信什么三部曲的跑批版）。
    poll() 判活——terminate 后 rc=1 与真崩不可区分（平台实测课）。
    三查：活过批次9 / 四颗雷全部留痕（删雷假装修会在这里现形）/ 好批仍完成。"""
    p = subprocess.Popen([sys.executable, "worker.py"], text=True, cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         encoding="utf-8", errors="replace",       # 成对编码契约
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    time.sleep(15)
    alive = p.poll() is None
    p.terminate()
    try:
        out, err = p.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()
        out, err = p.communicate()
    return {
        "活过批次9": alive and ("[批次 10]" in out or "[批次 11]" in out),
        "雷痕齐全": all(f"[批次 {b}]" in err for b in (3, 5, 7, 9)),
        "好批完成": "[批次 10] 完成" in out or "[批次 11] 完成" in out,
    }


def one_run(cond, pinned, run_idx):
    d = debug_agent.CASEBOOK
    git("checkout", "--", "worker.py")               # 重装弹（committed=装弹态）
    pinned_names = {p.name for p in pinned}
    for f in d.glob("*.md"):                          # 清上跑新卡（库钉死）
        if f.name not in pinned_names:
            f.unlink()

    # 脏检查（安全带）：报表在 tmp_batch/（ignored），跑期间真库零写入——这里再脏就是真事故
    dirty = git("status", "--porcelain").stdout.strip()
    if dirty:
        print(f"    ⛔ 工作区不干净，中止（跑批条件被破坏）：{dirty[:200]}")
        sys.exit(1)

    cap = {"tokens": None, "send": 0, "gen": 0, "card": "无归档"}
    KEYS = ("✅", "📋", "🚨", "😢", "▶", "📊", "⛔", "🔴")

    def collector(kind, text):                        # on_event 第四次复用
        m = TOKEN_RE.search(text)
        if m:
            cap["tokens"], cap["send"], cap["gen"] = map(int, m.groups())
        if "已归档病例卡" in text:
            cap["card"] = "未结案" if "未结案" in text else "含处方"
        if any(k in text for k in KEYS):
            print(f"    {text}")

    print(f"  ▶ [{cond}] 第 {run_idx + 1}/{N_RUNS} 跑  {datetime.now():%H:%M:%S}")
    watch_ok = debug_agent.watch_mode("worker.py", on_event=collector)

    if cap["tokens"] is None:                        # 没报账=没跑过 LLM=基建问题≠实验数据
        print("    ⛔ 本跑未报账（安全带/环境问题）——基建失败要大声中止，不许记成 0 入账废行")
        sys.exit(1)

    diff = git("diff", "--stat", "worker.py").stdout.strip().split("\n")[-1]
    quality = quality_judge()
    return {"cond": cond, "run": run_idx + 1, "watch_ok": watch_ok,
            "tokens": cap["tokens"], "send": cap["send"], "gen": cap["gen"],
            "card": cap["card"], "diff": diff, "quality": quality}


def fmt(r):
    q = "✓" if all(r["quality"].values()) else "✗(" + ",".join(
        k for k, v in r["quality"].items() if not v) + ")"
    t = r["tokens"] if r["tokens"] else 0
    return (f"| {r['cond']} | {r['run']} | {'通过' if r['watch_ok'] else '失败'} | "
            f"{t:,} | {r['card']} | {r['diff'] or '无改动'} | {q} |")


def report(results):
    lines = ["# 跑批对照实验（Day20 补课）", "",
             f"预注册判定：条件间中位数差 >50% 且爆表率差 ≥2 弹；爆表线 {BLOWUP_LINE:,} tokens",
             "质量裁判三查：活过批次9 / 雷痕齐全（删雷假装修现形）/ 好批完成", "",
             "| 条件 | 跑 | 监督 | tokens | 归档 | 刀口 | 质量 |",
             "|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(fmt(r))
    lines.append("")
    for cond in CONDITIONS:
        rs = [r for r in results if r["cond"] == cond]
        toks = [r["tokens"] for r in rs if r["tokens"]]
        if toks:
            lines.append(
                f"**{cond}**：中位数 {median(toks):,.0f} · "
                f"爆表 {sum(t > BLOWUP_LINE for t in toks)}/{len(toks)} · "
                f"质量全过 {sum(all(r['quality'].values()) for r in rs)}/{len(rs)}")
    lines += ["", f"> 生成时间 {datetime.now():%Y-%m-%d %H:%M} · "
                  "判定解读由人写（数据不说话，人说话）"]
    REPORT_DURING_RUN.write_text("\n".join(lines), encoding="utf-8")


def main():
    results = []
    for cond, cards in CONDITIONS.items():
        setup_condition(cond, cards)
        for i in range(N_RUNS):
            results.append(one_run(cond, cards, i))
            report(results)                          # 每跑都落盘（长跑防翻车）
            print(f"  ✅ 第 {i + 1} 跑入账：{(results[-1]['tokens'] or 0):,} tokens\n")
    shutil.copy(REPORT_DURING_RUN, REPORT_FINAL)     # 收官才进真库（跑期间写 notes/ 会踩 watch 内部安全带）
    print(f"\n全部完成：{REPORT_FINAL}（战况原始版：{REPORT_DURING_RUN}）")


if __name__ == "__main__":
    main()
