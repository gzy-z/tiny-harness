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

import json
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
REPORT = ROOT / "notes" / "bench_static.md"          # 复验战报（方差史）
REPORT_VERIFY = ROOT / "notes" / "bench_verify.md"   # 体检报告——分家（自测抓的互踩：共用一个文件时 --verify 会顶掉复验史）
PY = sys.executable
sys.path.insert(0, str(ROOT))
from prey_batch import extract_failed  # noqa: E402    # bench/ 子目录跑——根入 path 才能借 prey_batch（顶层一次，函数重写带不走）


def discover():
    """数据驱动：bench/tasks/*/task.json 即任务（清单即数据集）"""
    out = []
    for tj in sorted((BENCH / "tasks").glob("*/task.json")):
        out.append((tj.parent.name, json_load(tj)))
    return out


def json_load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def verify_one(tid, manifest):
    """快照原地验雷（零污染：不写字节码不开缓存）——快照必须红、指控集必须命中。
    数据集烂掉的两种死法：指控测试变绿（雷被修掉了=任务失效）/
    指控集对不上（快照漂移）。红得对不对和红不红一样重要（空包弹家族教训）。"""
    repo = BENCH / "tasks" / tid / "repo"
    from prey_batch import _task_env
    env = _task_env(repo, bytecode_lock=True)          # src 布局注入（Day29）+ 零污染锁
    cur_failed = set()
    for t in manifest["tests"]:
        r = subprocess.run([PY, "-m", "pytest", "-q", "-o", "addopts=",
                            "-p", "no:cacheprovider", t],
                           cwd=repo, text=True, capture_output=True, env=env)
        out = r.stdout or ""
        # 引擎分诊（事故三 + test_bench 实测补的第四种死法）：collection error 的
        # 输出是 "Interrupted: 1 error during collection"，三个老签名一个不沾，
        # 会掉进"快照全绿（雷没了）"的错误诊断——没跑 ≠ 绿 ≠ 雷没了，三态必须分开
        ENGINE_DEAD = ("unrecognized arguments", "no tests ran", "ERROR: usage",
                       "error during collection", "ERROR: collecting")
        if any(sig in out for sig in ENGINE_DEAD):
            return "BROKEN", "引擎没启动（环境红）"
        cur_failed |= set(extract_failed(out))
    expect = set(manifest["accusations"])
    if not cur_failed:
        return "BROKEN", "快照全绿（雷没了）"
    if cur_failed == expect:
        return "OK", f"{len(expect)} 指控全命中"
    miss = expect - cur_failed          # 指控不红了=雷失效
    if miss:
        return "DRIFT", f"{len(miss)} 条指控转绿（雷失效）+{len(cur_failed - expect)} 新红"
    return "DRIFT", f"多出 {len(cur_failed - expect)} 条新红（快照漂移）"


def _gold_lines(manifest):
    """金刀行数（上游 patch 的 +/- 行数和）——任务级刀口预算的标定基准"""
    patch = manifest.get("gold_patch") or ""
    n = 0
    for line in patch.splitlines():
        if (line.startswith("+") and not line.startswith("+++")) or \
           (line.startswith("-") and not line.startswith("---")):
            n += 1
    return n


def _collateral_verdict(hunt_verdict, full_failed, baseline_full):
    """全量终审（第二道护栏的判定层）：指控转绿还不够——猎场全量测试的
    红集不许超出装弹基线。宽刀误伤（打坏指控文件之外的测试）只有全量
    口径能看见（侦察实证：终审只查指控文件时，误伤是盲的）。
    返回 (最终判定, 误伤清单)。"""
    if not hunt_verdict.startswith("PASS"):
        return hunt_verdict, None
    collateral = sorted(set(full_failed) - set(baseline_full))
    if collateral:
        return f"FAIL(误伤{len(collateral)})", collateral
    return "PASS", collateral


def _scratchpad_policy(tid):
    """自适应开关（Day31，全量对照 +5.8% 的调优）：按方差史决定假设仪式开关。
    首见任务（无历史）= 开——防漫游优先（36 圈 FAIL→PASS 的保险）；
    全 PASS 历史（已知简单）= 关——假设仪式是纯开销（对照实测：一刀流任务
    +56~159%）；有 FAIL 史 = 开——漫游倾向任务。返回 True=开。"""
    runs = _load_runs().get(tid, {}).get("runs", [])
    if not runs:
        return True                       # 首见：保险优先
    return not all(r["verdict"] == "PASS" for r in runs)   # 有非 PASS 轮 → 开


def _vote_done(verdicts):
    """3 轮 2 胜的早停判定：2 胜或 2 败即定（最多 3 轮最少 2 轮）。"""
    n_pass = sum(1 for v in verdicts if v == "PASS")
    return n_pass == 2 or len(verdicts) - n_pass == 2


def run_one(tid, manifest):
    """复验猎杀：复制快照到 .work（原数据零接触）→ git 装弹 → debug_agent → 外壳终审。
    目录带时间戳唯一化——Windows 句柄残留会让 rmtree 静默失败（ignore_errors 吞错），
    固定目录名下一轮 copytree 直接撞车（首轮回放摔的那一跤）。
    hunt 终审只查指控文件；全量终审补第二只眼：全量红集 ⊆ 装弹基线才放行 PASS。"""
    from prey_batch import hunt, _task_env  # 组合根复用：同一把猎刀，不重铸（path 修正已置模块顶层）
    src = BENCH / "tasks" / tid / "repo"
    WORK.mkdir(exist_ok=True)
    d = WORK / f"{tid}_{time.strftime('%H%M%S')}"     # 每轮唯一目录，残留不再撞车
    shutil.copytree(src, d)
    subprocess.run(["git", "init", "-q", "."], cwd=d)
    subprocess.run(["git", "add", "-A"], cwd=d)
    subprocess.run(["git", "commit", "-qm", f"bench prey: {tid}"], cwd=d)
    print(f"  ▶ 开枪 {tid}（{manifest['issue']}）")
    # 任务级刀口预算标定：金刀 × 1.5（地板 4）——全局 12 对 227（金刀 5）过松、
    # 对窄任务全局 6 过紧。预算经 env 传给猎杀子进程（hunt 继承 os.environ）
    gold = _gold_lines(manifest)
    if gold:
        budget = max(4, -(-gold * 3 // 2))          # ceil(gold × 1.5)
        os.environ["TINYHARNESS_KNIFE_BUDGET"] = str(budget)
        print(f"    刀口预算（任务级）：金刀 {gold} 行 × 1.5 → {budget}")
    # 假设仪式自适应（Day31）：env 经 hunt 继承传给 debug_agent
    # （NO_SCRATCHPAD 语义=关；不设=开。矿机首杀=首见任务，天然默认开）
    if _scratchpad_policy(tid):
        os.environ.pop("TINYHARNESS_NO_SCRATCHPAD", None)
        print("    假设仪式：开（防漫游优先）")
    else:
        os.environ["TINYHARNESS_NO_SCRATCHPAD"] = "1"
        print("    假设仪式：关（方差史全 PASS 已知简单，省仪式开销）")
    res = hunt(d, manifest["tests"], f"{tid} {manifest['issue']}")
    baseline = manifest.get("baseline_full")
    if baseline is not None:
        v = subprocess.run([PY, "-m", "pytest", "-q", "-o", "addopts=",
                            "-o", "python_files=test*.py"], cwd=d, text=True,
                           capture_output=True, encoding="utf-8", errors="replace",
                           env=_task_env(d))            # src 布局注入（Day29 同族补漏）
        full_failed = extract_failed(v.stdout or "")
        verdict, collateral = _collateral_verdict(res["verdict"], full_failed, baseline)
        if verdict != res["verdict"]:
            print(f"    全量终审：{verdict} —— 误伤 {collateral[:3]}")
            res = {**res, "verdict": verdict,
                   "note": f"{res['note']}；误伤{len(collateral)}: {collateral[:2]}"}
        else:
            print(f"    全量终审：全量零新红（指控之外也干净）")
    return res


def _load_runs():
    p = WORK / "results.json"
    return json_load(p) if p.exists() else {}


def _save_run(tid, issue, res):
    """复验成绩落盘（每杀一存）——单轮结果不许只活在内存里（断点续跑 + 方差史）"""
    runs = _load_runs()
    runs.setdefault(tid, {"issue": issue, "runs": []})["runs"].append(
        {"tokens": res["tokens"], "verdict": res["verdict"], "note": res["note"],
         "ts": time.strftime("%m-%d %H:%M")})
    (WORK / "results.json").write_text(json.dumps(runs, ensure_ascii=False, indent=1),
                                       encoding="utf-8")


def write_report(rows, mode):
    lines = ["# 静态任务集复验（bench/ · 双矿九杀固化）", "",
             "预注册判定：PASS = 任务指控集全部转绿且无新失败（外壳终审亲测，不采信 Agent 自述）",
             "任务集即数据：bench/tasks/*/task.json（含上游 gold_patch 与刀口对比注记）；",
             "复验在 bench/.work 的快照副本上跑，原数据零接触；复验杀不进病历库（防重复挂号）。",
             "复验成绩持久化在 bench/.work/results.json（方差史），报表从持久层重建。", "",
             f"## 本轮（{mode} · {time.strftime('%Y-%m-%d %H:%M')}）", ""]
    if mode == "verify":
        lines += ["| 任务 | 集成度 | 说明 |", "|---|---|---|"]
        for tid, status, note in rows:
            lines.append(f"| {tid} | {status} | {note} |")
    else:
        lines += ["| 任务 | issue | 复验史（tokens · 判定 · 刀口） | 任务级 |", "|---|---|---|---|"]
        passes = total = task_pass = 0
        for tid, entry in sorted(rows.items()):
            hist = "；".join(f"{r['tokens'] or 0:,} · {r['verdict']} · {r['note']}" for r in entry["runs"])
            ok = any(r["verdict"] == "PASS" for r in entry["runs"])
            task_pass += ok
            passes += sum(1 for r in entry["runs"] if r["verdict"] == "PASS")
            total += len(entry["runs"])
            lines.append(f"| {tid} | {entry['issue']} | {hist} | {'PASS' if ok else 'FAIL'} |")
        lines += ["",
                  f"**任务级判定：{task_pass}/{len(rows)}**（预注册：任一轮指控全绿且无新失败即任务 PASS——含自动补枪）",
                  f"**轮次通过率：{passes}/{total}**（每轮独立计——方差不许被任务级数字吃掉）", ""]
    lines += ["", f"> 生成时间 {time.strftime('%Y-%m-%d %H:%M')} · 判定解读由人写（数据不说话，人说话）"]
    out = REPORT_VERIFY if mode == "verify" else REPORT   # 分家：体检报告不顶掉复验史
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n报表：{out}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    extra = [a for a in sys.argv[2:] if not a.startswith("--")]
    only = extra[0] if extra else None
    no_retry = "--no-retry" in sys.argv     # 实验模式：单轮裸测（护栏 A/B 的预注册要求——补枪不许污染单轮通过率）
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
        for tid, m in tasks:
            res = run_one(tid, m)
            _save_run(tid, m["issue"], res)
            print(f"    终审：{res['verdict']} · {res['tokens'] or 0:,} tokens")
            # 失败自动补枪（缺点清单#1）：单轮 ~90% → 任务级双轮 ~99%。
            # 补枪成绩同样入方差史——不覆盖首跑失败，两个数分开报
            if not res["verdict"] == "PASS" and not no_retry:
                print(f"    🔁 {tid} 首跑未过，自动补枪一轮")
                res2 = run_one(tid, m)
                _save_run(tid, m["issue"], res2)
                print(f"    补枪终审：{res2['verdict']} · {res2['tokens'] or 0:,} tokens")
        write_report(_load_runs(), "run")

    elif mode == "--vote":
        # 高方差任务多轮投票（Day31 双星四连败的根治方向）：单轮 verdict 被
        # LLM 采样方差污染（同配置不同行为），3 轮 2 胜把方差在任务层吸收。
        # 轮间不补枪（补枪与投票是两种兜底，混用浪费）；scratchpad 固定开
        # （公平口径——不许因 results 落账让轮间配置漂移）
        if not only:
            print("⛔ --vote 需要指定任务：bench/run.py --vote <tid>")
            return
        m = dict(discover())[only]
        os.environ.pop("TINYHARNESS_NO_SCRATCHPAD", None)   # 投票轮固定开
        verdicts = []
        for i in range(3):
            res = run_one(tid=only, manifest=m)
            _save_run(only, m["issue"], res)
            verdicts.append(res["verdict"])
            n_pass = sum(1 for v in verdicts if v == "PASS")
            print(f"    投票第 {i + 1} 轮：{res['verdict']}（{n_pass} 胜 / "
                  f"{len(verdicts) - n_pass} 败）· {res['tokens'] or 0:,} tokens")
            if _vote_done(verdicts):                            # 早停：2 胜或 2 败已定
                break
        final = "PASS" if sum(1 for v in verdicts if v == "PASS") >= 2 else "FAIL"
        print(f"\n🗳️ {only} 投票判定：{final}（{' vs '.join(verdicts)}）")
        # 投票判定写进方差史 note（判定解读由人写）
        runs = _load_runs()
        runs.setdefault(only, {"issue": m["issue"], "runs": []})["vote"] = {
            "verdict": final, "rounds": verdicts,
            "ts": time.strftime("%m-%d %H:%M")}
        (WORK / "results.json").write_text(
            json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")

    elif mode == "--report":
        # 从持久层重建报表——补录/复盘用（战果落了盘，报表随时可重铸）
        runs = _load_runs()
        if not runs:
            print("⛔ 持久层空（bench/.work/results.json）——先跑 --run")
            return
        write_report(runs, "run")

    else:
        print(__doc__)


if __name__ == "__main__":
    main()
