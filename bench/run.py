"""bench/run.py — 静态任务集跑台：离线验雷（--verify）+ 复验猎杀（--run）

B 菜交付物：双矿九杀矿脉固化成离线数据集——clone 即跑、不依赖 GitHub 窗口、
n 复验随时开。数据驱动（bench/tasks/*/task.json 即任务，无硬编码清单）。

用法：
  .venv\\Scripts\\python bench/run.py --verify           # 数据集完整性：快照必须红、指控集必须命中
  .venv\\Scripts\\python bench/run.py --run [任务id]     # 猎杀全部或指定任务（复制快照到 .work，不碰原数据）
  .venv\\Scripts\\python bench/run.py --report           # 只重写报表

预注册判定（与 prey_batch 同一条，跑前写死）：
  PASS = 任务指控集全部转绿且无新失败（外壳终审亲跑 pytest，不采信 Agent 自述）
  复验杀不进病例库（TINYHARNESS_NO_CASEBOOK：同一 bug 一张卡，病历库是复诊库不是战绩账本）
"""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "bench"
WORK = BENCH / ".work"
REPORT = ROOT / "notes" / "bench_static.md"
PY = sys.executable


def discover():
    """数据驱动：bench/tasks/*/task.json 即任务（清单即数据集）"""
    out = []
    for tj in sorted((BENCH / "tasks").glob("*/task.json")):
        out.append((tj.parent.name, json_load(tj)))
    return out


def json_load(p):
    import json
    return json.loads(p.read_text(encoding="utf-8"))


def verify_one(tid, manifest):
    """快照原地验雷（零污染：不写字节码不开缓存）——快照必须红、指控集必须命中。
    数据集烂掉的两种死法：指控测试变绿（雷被修掉了=任务失效）/
    指控集对不上（快照漂移）。红得对不对和红不红一样重要（空包弹家族教训）。"""
    repo = BENCH / "tasks" / tid / "repo"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    cur_failed = set()
    for t in manifest["tests"]:
        r = subprocess.run([PY, "-m", "pytest", "-q", "-o", "addopts=",
                            "-p", "no:cacheprovider", t],
                           cwd=repo, text=True, capture_output=True, env=env)
        out = r.stdout or ""
        if "unrecognized arguments" in out or "no tests ran" in out or "ERROR: usage" in out:
            return "BROKEN", "引擎没启动（环境红）"
        cur_failed |= set(re.findall(r"FAILED (\S+)", out))
    expect = set(manifest["accusations"])
    if not cur_failed:
        return "BROKEN", "快照全绿（雷没了）"
    if cur_failed == expect:
        return "OK", f"{len(expect)} 指控全命中"
    miss = expect - cur_failed          # 指控不红了=雷失效
    if miss:
        return "DRIFT", f"{len(miss)} 条指控转绿（雷失效）+{len(cur_failed - expect)} 新红"
    return "DRIFT", f"多出 {len(cur_failed - expect)} 条新红（快照漂移）"


def run_one(tid, manifest):
    """复验猎杀：复制快照到 .work（原数据零接触）→ git 装弹 → debug_agent → 外壳终审"""
    sys.path.insert(0, str(ROOT))        # bench/ 子目录跑——根目录入 path 才能借到 prey_batch
    from prey_batch import hunt          # 组合根复用：同一把猎刀，不重铸
    src = BENCH / "tasks" / tid / "repo"
    d = WORK / tid
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(src, d)
    subprocess.run(["git", "init", "-q", "."], cwd=d)
    subprocess.run(["git", "add", "-A"], cwd=d)
    subprocess.run(["git", "commit", "-qm", f"bench prey: {tid}"], cwd=d)
    print(f"  ▶ 开枪 {tid}（{manifest['issue']}）")
    return hunt(d, manifest["tests"], f"{tid} {manifest['issue']}")


def write_report(rows, mode):
    lines = ["# 静态任务集复验（bench/ · 双矿九杀固化）", "",
             "预注册判定：PASS = 任务指控集全部转绿且无新失败（外壳终审亲测，不采信 Agent 自述）",
             "任务集即数据：bench/tasks/*/task.json（含上游 gold_patch 与刀口对比注记）；",
             "复验在 bench/.work 的快照副本上跑，原数据零接触；复验杀不进病历库（防重复挂号）。", "",
             f"## 本轮（{mode} · {time.strftime('%Y-%m-%d %H:%M')}）", ""]
    if mode == "verify":
        lines += ["| 任务 | 集成度 | 说明 |", "|---|---|---|"]
        for tid, status, note in rows:
            lines.append(f"| {tid} | {status} | {note} |")
    else:
        lines += ["| 任务 | issue | tokens | 判定 | 刀口 |", "|---|---|---|---|---|"]
        passes = 0
        for tid, res in rows:
            if res["verdict"] == "PASS":
                passes += 1
            lines.append(f"| {tid} | {res['issue']} | {res['tokens'] or 0:,} | "
                         f"{res['verdict']} | {res['note']} |")
        lines += ["", f"**复验修复率：{passes}/{len(rows)}**", ""]
    lines += ["", f"> 生成时间 {time.strftime('%Y-%m-%d %H:%M')} · 判定解读由人写（数据不说话，人说话）"]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n报表：{REPORT}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--verify"
    only = sys.argv[2] if len(sys.argv) > 2 else None
    tasks = [(t, m) for t, m in discover() if not only or t == only]
    if not tasks:
        print("⛔ 没找到任务（bench/tasks/*/task.json）")
        return

    if mode == "--verify":
        rows = []
        for tid, m in tasks:
            status, note = verify_one(tid, m)
            rows.append((tid, status, note))
            mark = {"OK": "✓", "DRIFT": "⚠", "BROKEN": "⛔"}[status]
            print(f"  {mark} {tid}：{status} —— {note}")
        ok = sum(1 for _, s, _ in rows if s == "OK")
        print(f"\n数据集成度：{ok}/{len(rows)}")
        write_report(rows, "verify")

    elif mode == "--run":
        # 复验不进病历库：同一 bug 一张卡（bench 是复验台，不是战绩账本）
        os.environ["TINYHARNESS_NO_CASEBOOK"] = "1"
        rows = []
        for tid, m in tasks:
            res = run_one(tid, m)
            res["issue"] = m["issue"]
            rows.append((tid, res))
            print(f"    终审：{res['verdict']} · {res['tokens'] or 0:,} tokens")
        write_report(rows, "run")

    elif mode == "--report":
        print("报表只读模式没实现（报表由 verify/run 自动写）")

    else:
        print(__doc__)


if __name__ == "__main__":
    main()
