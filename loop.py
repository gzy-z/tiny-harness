"""loop.py — 通用 Agent 循环引擎：主 Agent 和子 Agent 共用的唯一实现。
防御纵深（语义重试/重复检测/防撞墙/截断）都在这里，谁调用谁受益。"""
import json

from context import truncate_for_context
from llm import MODEL, chat_stream
from tools import TOOL_FUNCS


def required_params(name, tools):
    """从菜单查某工具的必填参数集合"""
    for t in tools:
        if t["function"]["name"] == name:
            return set(t["function"]["parameters"].get("required", []))
    return set()

def run_loop(messages, tools, max_rounds=10, show_thinking=True, indent="", on_event=None,on_chunk=None, on_round=None):
    """跑完一个任务……返回最终回答；预算耗尽时打捞阶段性发现。
    契约：收工的最终回答由引擎统一 append 进 messages，调用方只管展示。
    on_event(kind, text)：事件回调，默认 print——REPL 不变，Web 端接 SSE。
    on_round(tool_counts)：每圈收尾回调，返回字符串则注入为下一圈的护栏提示——
    机制在引擎（记账+注入口），策略在调用方（如调试 Agent 的下刀时机护栏）。"""
    emit = on_event or (lambda kind, text: print(f"{indent}{text}"))
    seen = {}          # 重复调用计票器（每次调用 run_loop 自动重置）
    findings = []      # 各圈的进展自述（预算耗尽时打捞）
    p_total = c_total = 0    # 成本轮次 token 统计（近似值，不含重试废单）
    tool_counts = {}   # 工具名 → 次数（跨圈累计——护栏的账本）

    for i in range(max_rounds):
        emit("round", f"———— 第 {i + 1} 圈 ————")
        msg = None
        for _reask in range(3):        # 语义级重试：参数被坏节点抽走就重问
            msg, usage = chat_stream(model=MODEL, messages=messages, tools=tools,
                                     show_thinking=show_thinking,on_chunk=on_chunk)
            p_total += getattr(usage, "prompt_tokens", 0) or 0
            c_total += getattr(usage, "completion_tokens", 0) or 0
            lost = any(
                not tc["function"]["arguments"].strip()
                and required_params(tc["function"]["name"], tools)
                for tc in (msg.get("tool_calls") or [])
            )
            if not lost:
                break
            emit("warn", "⚠️ 参数丢失（坏节点），重新点单...")

        if not msg.get("tool_calls"):                    # 收工
            messages.append(msg)                         # 最终回答也进历史（修复悬空复读）
            emit("stats", f"📊 消耗 {p_total + c_total} tokens"
                          f"（发送 {p_total} / 生成 {c_total}，不含重试废单）")
            return msg.get("content") or "(无内容)"

        if msg.get("content"):
            findings.append(msg["content"])              # 攒面包屑
        messages.append(msg)

        for tc in msg["tool_calls"]:
            args = json.loads(tc["function"]["arguments"] or "{}")
            emit("tool_call", f"模型点菜: {tc['function']['name']}({args})")
            name = tc["function"]["name"]
            tool_counts[name] = tool_counts.get(name, 0) + 1
            func = TOOL_FUNCS.get(name)

            key = f"{name}:{tc['function']['arguments']}"
            seen[key] = seen.get(key, 0) + 1
            if func is None:
                # 菜单/厨房不一致不许崩整场任务（scratchpad A/B 实验 A 组实弹：
                # prompt 提了工具而开关摘了注册 → KeyError 直接掀桌）——
                # 回错误让模型换路，任务活着
                result = f"工具 {name} 不在厨房注册表。请改用菜单里的其它工具。"
            elif seen[key] > 2:                            # 同调用第3次起劝退
                result = (f"你已用完全相同的参数调用过 {seen[key] - 1} 次，"
                         "结果都相同。请更换参数或基于已有结果回答。")
            else:
                try:
                    result = func(**args)
                except TypeError as e:
                    result = f"参数调用出错: {e}。请检查参数名和菜单 schema 是否一致。"
            result = truncate_for_context(str(result))
            emit("tool_result", f"执行结果: {result[:100]}")
            messages.append({"role": "tool", "tool_call_id": tc["id"],
                             "content": result})

        # 圈尾护栏口：策略由调用方注入（返回提示字符串则进下一圈的上下文）
        if on_round:
            nudge = on_round(dict(tool_counts))
            if nudge:
                messages.append({"role": "user", "content": nudge})
                emit("warn", f"🚧 {nudge[:120]}")
    # 预算耗尽：打捞而不是空手而归
    emit("stats", f"📊 消耗 {p_total + c_total} tokens"
                  f"（发送 {p_total} / 生成 {c_total}，不含重试废单）")
    partial = "\n".join(findings)[-600:]
    return f"(圈数耗尽。阶段性发现：\n{partial}\n建议：基于以上直接总结，勿从零重做)"