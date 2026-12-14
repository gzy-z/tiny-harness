"""llm.py — 发动机舱：通道注册表 + 通道级容错的 chat()/chat_stream()

通道才是故障域，模型不是——三个替补模型挤同一中转站是假冗余（10-05 九连败
实锤：通道一断，主力+替补全军覆没）。真冗余的粒度是通道：每通道独立
(base_url, api_key, model)，主力躺了换整条通道，而不是换个名字重连同一条。
"""

import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError

load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL = os.environ["LLM_MODEL"]
FALLBACKS = ["glm-5.2", "kimi-k2.7-code"]   # 替补席：10-05 大逃杀幸存者（同通道内的模型替补）


# ---------- 通道注册表：主力 + 可选备用（.env 里 LLM_BASE_URL_2 / _API_KEY_2 / _MODEL_2 递增） ----------
def _load_channels():
    chs = [{
        "name": "main",
        "base_url": os.environ["LLM_BASE_URL"],
        "api_key": os.environ["LLM_API_KEY"],
        "models": [MODEL] + FALLBACKS,
    }]
    i = 2
    while os.environ.get(f"LLM_BASE_URL_{i}"):      # 有几条备用配几条，没有就只有主力
        chs.append({
            "name": f"backup{i}",
            "base_url": os.environ[f"LLM_BASE_URL_{i}"],
            "api_key": os.environ.get(f"LLM_API_KEY_{i}", os.environ["LLM_API_KEY"]),
            "models": [os.environ[f"LLM_MODEL_{i}"]],
        })
        i += 1
    return chs


CHANNELS = _load_channels()

_clients = {}      # 懒建缓存 {通道名: OpenAI}——备用通道用不到就不建


def _client_for(ch):
    """通道 → 它的专属 client。备用的 key/地址坏了也不影响别人。"""
    if ch["name"] not in _clients:
        _clients[ch["name"]] = OpenAI(api_key=ch["api_key"], base_url=ch["base_url"])
    return _clients[ch["name"]]


client = OpenAI(api_key=CHANNELS[0]["api_key"], base_url=CHANNELS[0]["base_url"])
# ↑ 主力通道的直连 client（兼容诊断脚本 diag_*.py / compare_edit.py 的旧用法）


def _candidates(override=None):
    """候选序 = 通道 × 模型：主力通道全席 → 备用通道逐个。override 顶替主力模型位。"""
    out = []
    for ch in CHANNELS:
        models = ([override] + FALLBACKS) if (override and ch is CHANNELS[0]) else ch["models"]
        out += [(ch, m) for m in models]
    return out


# ---------- 通道熔断器（重试风暴的闸刀，缺点清单#7）----------
# 一次调用内的换通道只救当次；跨调用的失败没有记忆——中转站挂掉的时代，
# 每次 chat 都从头撞死通道。熔断：连续 3 次通道级失败 → 坐冷板凳 5 分钟，
# 冷却到期自然放行一发试探（半开）；成功即复位。全通道熔断 = fail-closed 明报。
_BREAKER = {}
_BREAKER_N = 3             # 连续 N 次通道级失败 → 熔断
_BREAKER_COOLDOWN = 300    # 冷板凳时长（秒）


def _breaker_open(name):
    return _BREAKER.get(name, {}).get("until", 0) > time.time()


def _breaker_hit(name, why):
    b = _BREAKER.setdefault(name, {"fails": 0, "until": 0})
    b["fails"] += 1
    if b["fails"] >= _BREAKER_N:
        b["until"] = time.time() + _BREAKER_COOLDOWN
        print(f"[{name}] 连续 {b['fails']} 次通道级失败（{why}）→ 熔断 {_BREAKER_COOLDOWN}s")


def _breaker_ok(name):
    """通道成功 → 记账清零（半开试探成功，恢复在席）"""
    b = _BREAKER.get(name)
    if b and b["fails"]:
        b["fails"] = 0


def chat(**kwargs):
    """生产级调用：模型内重试（指数退避 2s→4s）→ 同通道换替补 → 换通道。
    APIConnectionError（连不上）= 通道级信号：不耗同通道候选，直接换下一位。
    通道级失败入熔断账：连续 3 次 → 坐冷板凳（重试风暴的闸刀）。"""
    cands = [(ch, m) for ch, m in _candidates(kwargs.pop("model", None))
             if not _breaker_open(ch["name"])]
    if not cands:
        raise RuntimeError(f"全通道熔断中（冷却 {_BREAKER_COOLDOWN}s 内连续通道级失败）"
                           "——fail-closed：等冷却到期自动半开，或查通道配置")
    for i, (ch, m) in enumerate(cands):
        for attempt in range(3):
            try:
                resp = _client_for(ch).chat.completions.create(model=m, **kwargs)
                _breaker_ok(ch["name"])
                return resp
            except APIConnectionError:
                _breaker_hit(ch["name"], "连不上")
                if i < len(cands) - 1:
                    nxt = cands[i + 1]
                    print(f"[{ch['name']}/{m}] 通道级故障（连不上）→ 换 {nxt[0]['name']}/{nxt[1]}")
                    break                   # 连不上重试没意义：换人
                raise                       # 最后一位也连不上：真·全网瘫
            except Exception:
                if attempt < 2:
                    wait = 2 ** (attempt + 1)          # 2秒 → 4秒，指数退避
                    print(f"[{ch['name']}/{m} 第{attempt+1}次失败，{wait}秒后重试...]")
                    time.sleep(wait)
                elif i < len(cands) - 1:
                    _breaker_hit(ch["name"], "三连败")
                    nxt = cands[i + 1]
                    print(f"[{ch['name']}/{m}] 三连败 → 换 {nxt[0]['name']}/{nxt[1]}")
                else:
                    _breaker_hit(ch["name"], "三连败·全网")
                    raise   # 所有通道所有模型都尽力了，真·全挂

def chat_stream(**kwargs):
    show_think = kwargs.pop("show_thinking", True)
    on_chunk = kwargs.pop("on_chunk", None)  # 字级回调：on_chunk("think"/"answer", text)

    # 终端打字机渲染器（默认回调）：前缀只打一次、end="" 续写——REPL 逐字兼容
    state = {"think": False, "answer": False}

    def term_render(kind, text):
        if kind == "think":
            if not state["think"]:
                print("〔思考〕", end="", flush=True)
                state["think"] = True
            if show_think:
                print(text, end="", flush=True)
        else:
            if not state["answer"]:
                print("\n〔回答〕", end="", flush=True)
                state["answer"] = True
            print(text, end="", flush=True)

    emit_chunk = on_chunk or term_render
    cands = [(ch, m) for ch, m in _candidates(kwargs.pop("model", None))
             if not _breaker_open(ch["name"])]
    if not cands:
        raise RuntimeError(f"全通道熔断中（冷却 {_BREAKER_COOLDOWN}s 内连续通道级失败）"
                           "——fail-closed：等冷却到期自动半开，或查通道配置")
    for i, (ch, m) in enumerate(cands):
        for attempt in range(3):
            try:
                stream = _client_for(ch).chat.completions.create(
                    model=m, stream=True,
                    stream_options={"include_usage": True},   # 流末附账单（中转站已验证支持）
                    **kwargs)
                content = ""
                usage = None   # 流末 usage chunk 填充
                calls = {}      # 按序号收纳碎片：{序号: {"id","name","arguments"}}

                in_think = in_answer = False
                for chunk in stream:
                    if getattr(chunk, "usage", None):
                        usage = chunk.usage   # 账单 chunk（choices 为空，先抓再 continue）
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta
                    if not delta:
                        continue

                    # 碎片零：思考流（有的字段叫 reasoning，有的叫 reasoning_content，
                    # 两个都试 = 兼容层，多供应商世界的求生技能）
                    think = getattr(delta, "reasoning", None) or getattr(delta, "reasoning_content", None)
                    if think:
                        emit_chunk("think", think)

                    # 碎片一：正文（打字机本体）
                    if delta.content:
                        content += delta.content
                        emit_chunk("answer", delta.content)

                    # 碎片二：工具调用（只攒不打，原样保留）
                    if delta.tool_calls:
                        for tc in delta.tool_calls:
                            slot = calls.setdefault(
                                tc.index, {"id": "", "name": "", "arguments": ""})
                            if tc.id:
                                slot["id"] = tc.id
                            if tc.function:
                                if tc.function.name:
                                    slot["name"] = tc.function.name
                                if tc.function.arguments:
                                    slot["arguments"] += tc.function.arguments
                if on_chunk is None:
                    print()   # 终端打字机收尾换行（Web 端不需要）
                msg = {"role": "assistant", "content": content or None}
                if calls:
                    msg["tool_calls"] = [
                        {"id": c["id"], "type": "function",
                         "function": {"name": c["name"], "arguments": c["arguments"]}}
                        for _, c in sorted(calls.items())
                    ]
                if not content and not calls:      # ← 挪出来：与 if calls 对齐
                    raise ValueError("空响应：疑似网关返回了空流")
                _breaker_ok(ch["name"])
                return msg, usage

            except APIConnectionError:
                _breaker_hit(ch["name"], "连不上")
                if i < len(cands) - 1:
                    nxt = cands[i + 1]
                    print(f"\n[{ch['name']}/{m}] 通道级故障（连不上）→ 换 {nxt[0]['name']}/{nxt[1]}")
                    break                   # 流还没开始就连不上：换通道，别重连死通道
                raise
            except Exception:
                if attempt < 2:
                    wait = 2 ** (attempt + 1)
                    print(f"\n[-- 输出中断，{wait}秒后重试（上方残段可忽略）--]")
                    time.sleep(wait)
                elif i < len(cands) - 1:
                    _breaker_hit(ch["name"], "三连败")
                    nxt = cands[i + 1]
                    print(f"[{ch['name']}/{m} 三连败 → 换 {nxt[0]['name']}/{nxt[1]}]")
                else:
                    _breaker_hit(ch["name"], "三连败·全网")
                    raise