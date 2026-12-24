"""subagent.py — 子Agent：用一次性的干净上下文，换回一份浓缩结论"""
from loop import run_loop
from tools import TOOLS

# 最小权限：只读调研员（没有刀，就没有误伤；没有spawn，就没有递归）
SUB_TOOLS = [t for t in TOOLS if t["function"]["name"] in ("read_file", "list_dir")]

READ_TOOLS = ("read_file", "list_dir")


def _recon_converge_factory():
    """调研收敛护栏（Day32 实测：spawn 两轮 8 圈无产出——调研员读到上头不收尾）。
    读 ≥5 处还没有收尾迹象 → 推一把"立即总结"；只触发一次不唠叨。"""
    fired = {"done": False}

    def on_round(tool_counts):
        if fired["done"]:
            return None
        reads = sum(tool_counts.get(t, 0) for t in READ_TOOLS)
        if reads < 5:
            return None
        fired["done"] = True
        return ("调研提示：你已读了 5 处，信息已足够——立即停止探索，"
                "基于已有发现写出不超过 150 字的结论收尾。")

    return on_round


def spawn_agent(task: str) -> str:
    """派一个子Agent独立调研，返回浓缩结论（只读权限，12圈+收敛护栏）"""
    messages = [
        {"role": "system", "content": "你是调研员，只调查不修改。"
                                      "每圈尽量批量调用工具，信息够用就收尾。"
                                      "最后用不超过150字总结。"},
        {"role": "user", "content": task},
    ]
    return run_loop(messages, SUB_TOOLS, max_rounds=12,
                    show_thinking=False, indent="    ",
                    on_round=_recon_converge_factory())
