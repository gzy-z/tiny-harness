"""debug_agent.py — 调试 Agent：红测试进，绿测试出（SWE-agent 迷你版）

用法：.venv\\Scripts\\python debug_agent.py test_debug_target.py
外壳三步：① 喂失败报告 → ② Agent 定位/修复/自验 → ③ pytest 裁决，红就再来
铁律：测试是唯一裁判 / 最小修改 / 工作区干净起跑（修砸可回滚）
"""

import subprocess
import sys

from llm import MODEL  # noqa: F401  (组合根惯例：模型声明在此)
from loop import run_loop
from tools import TOOLS, TOOL_FUNCS, tool_to_schema


# ---------- 专用工具：跑测试（白名单刀——固定命令，无确认门，比 run_command 安全） ----------
def run_tests(target=""):
    """跑 pytest 测试并返回完整输出——这是你的眼睛和唯一裁判

    Args:
        target: 测试文件名（如 test_debug_target.py），留空跑全量哨兵
    """
    cmd = [sys.executable, "-m", "pytest", "-q"] + ([target] if target else [])
    r = subprocess.run(cmd, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL,  # 防句柄继承（stdio 死锁课的肌肉记忆）
                       timeout=600)
    out = (r.stdout + r.stderr)[-3000:]      # 报文截断：不许裸奔进上下文
    return f"$ {' '.join(cmd)}\n{out}"


DEBUG_TOOLS = [t for t in TOOLS if t["function"]["name"] in
               ("read_file", "str_replace", "list_dir", "now", "search_memory")]
DEBUG_TOOLS.append(tool_to_schema(run_tests))
TOOL_FUNCS["run_tests"] = run_tests

SYSTEM_PROMPT = (
    "你是调试专家。用户会给你失败的 pytest 输出，你的任务是定位 bug 并修复，"
    "然后调用 run_tests 验证，直到全绿。\n"
    "铁律：\n"
    "1. 测试是唯一裁判——run_tests 全绿才算修好，禁止口头宣布完成。\n"
    "2. 最小修改——只改导致失败的源代码，不许顺手重构。\n"
    "3. 只修源文件，禁止修改测试文件让测试变绿（那是作弊，会被发现）。"
)

MAX_DEBUG_ROUNDS = 3   # 外壳轮次上限（每轮内部引擎还有自己的预算）


def run_pytest(target):
    """外壳自己的裁决跑（和 run_tests 同源，不经过模型）"""
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"] + ([target] if target else []),
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    return r.stdout


def is_green(report):
    return "failed" not in report and "error" not in report.lower()


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else ""

    # 安全带：工作区必须干净——修砸了 git checkout 一键回滚
    dirty = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("⛔ 工作区不干净，先 commit 或 stash——修砸了得有回滚路：")
        print(dirty[:300])
        return

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for i in range(MAX_DEBUG_ROUNDS):
        report = run_pytest(target)
        if is_green(report):
            print(f"✅ 测试全绿，无需调试（第 {i} 轮检查）。")
            return
        print(f"\n———— 调试第 {i + 1} 轮：失败报告喂给 Agent ————")
        print(report[-400:])
        messages.append({"role": "user", "content":
                         f"pytest 输出如下，请定位修复，并调用 run_tests 验证：\n\n{report[-2500:]}"})
        answer = run_loop(messages, DEBUG_TOOLS, max_rounds=12)
        print(f"\n———— Agent 第 {i + 1} 轮总结：{answer[:200]} ————")

    # 终审：外壳自己跑一次，不采信模型的自述
    final = run_pytest(target)
    if is_green(final):
        print("\n🎉 修好了：测试全绿。手术刀口（git diff）：")
        subprocess.run(["git", "diff"])
    else:
        print("\n😢 3 轮未修复。git diff 看它动过哪里，git checkout -- . 可一键回滚。")
        print(final[-400:])


if __name__ == "__main__":
    main()
