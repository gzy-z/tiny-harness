"""test_llm.py — 通道级容错哨兵（B 菜：治共享故障域——替补模型挤同一通道=假冗余）

不碰网络：_client_for 的缓存字典直接塞假货（通道注册表 + 假 client 成对换装）。
"""

import os
import time
from types import SimpleNamespace

# 手术台不碰网络：llm.py import 门槛需要三个环境变量，垫假砖（test_casebook 同款）
os.environ.setdefault("LLM_API_KEY", "test-dummy")
os.environ.setdefault("LLM_BASE_URL", "http://localhost:9")
os.environ.setdefault("LLM_MODEL", "test-model")

import pytest  # noqa: E402
import llm  # noqa: E402


class _FakeCompletions:
    """假 completions：behavior 是异常就抛，是对象就返回（create 的返回值）"""

    def __init__(self, behavior):
        self.behavior = behavior
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.behavior, Exception):
            raise self.behavior
        return self.behavior


def _fake(behavior):
    return SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions(behavior)))


def _install(monkeypatch, channels, behaviors):
    """通道注册表 + 对应假 client 成对装上——_client_for 命中缓存直接返回假货。
    熔断状态一并清零：通道级失败测试会真实记账，跨测试泄漏会把后面的死通道
    直接熔断掉（哨兵自己差点中的招）。"""
    monkeypatch.setattr(llm, "CHANNELS", channels)
    monkeypatch.setattr(llm, "_BREAKER", {})
    llm._clients.clear()
    for ch, b in zip(channels, behaviors):
        llm._clients[ch["name"]] = _fake(b)
    return channels


def test_candidates_order_and_override(monkeypatch):
    """候选序契约：通道×模型——主力全席在前，备用通道殿后；override 顶主力位"""
    chs = [{"name": "main", "models": ["a", "b"]}, {"name": "backup", "models": ["c"]}]
    monkeypatch.setattr(llm, "CHANNELS", chs)
    got = [(c["name"], m) for c, m in llm._candidates()]
    assert got == [("main", "a"), ("main", "b"), ("backup", "c")]
    got2 = [(c["name"], m) for c, m in llm._candidates("x")]
    assert got2[0] == ("main", "x") and got2[-1] == ("backup", "c")


def test_chat_fails_over_to_backup_channel(monkeypatch):
    """主力网关坏（可重试型异常）→ 重试满 3 次 → 换通道成功"""
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)      # 不真睡
    chs = [
        {"name": "dead", "base_url": "http://x", "api_key": "k", "models": ["m1"]},
        {"name": "alive", "base_url": "http://y", "api_key": "k", "models": ["m2"]},
    ]
    _install(monkeypatch, chs, [RuntimeError("网关 502"), SimpleNamespace(content="OK")])
    out = llm.chat(messages=[{"role": "user", "content": "hi"}])
    assert out.content == "OK"
    assert len(llm._clients["dead"].chat.completions.calls) == 3   # 重试满 3 次才换人


def test_connection_error_jumps_channel_immediately(monkeypatch):
    """APIConnectionError = 通道级信号：不耗同通道剩余模型，直接换下一位。
    主力带 3 个模型也只连 1 次（对比假冗余时代：3 模型 × 3 重试 = 9 连败）"""
    import openai
    chs = [
        {"name": "dead", "base_url": "http://x", "api_key": "k", "models": ["m1", "m2", "m3"]},
        {"name": "alive", "base_url": "http://y", "api_key": "k", "models": ["m9"]},
    ]
    _install(monkeypatch, chs, [openai.APIConnectionError(message="连不上", request=None),
                                 SimpleNamespace(content="OK")])
    out = llm.chat(messages=[{"role": "user", "content": "hi"}])
    assert out.content == "OK"
    # 每个模型只连 1 次不重试（3 模型=3 连），对比假冗余时代：3 模型×3 重试=9 连败+18s 睡眠
    assert len(llm._clients["dead"].chat.completions.calls) == 3


def test_chat_stream_fails_over_to_backup(monkeypatch):
    """流式路径同样换通道：死通道网关坏 → 备用通道流出正常 chunk"""
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    delta = SimpleNamespace(content="你好", tool_calls=None,
                             reasoning=None, reasoning_content=None)
    chunk = SimpleNamespace(choices=[SimpleNamespace(delta=delta)], usage=None)
    chs = [
        {"name": "dead", "base_url": "http://x", "api_key": "k", "models": ["m1"]},
        {"name": "alive", "base_url": "http://y", "api_key": "k", "models": ["m2"]},
    ]
    _install(monkeypatch, chs, [RuntimeError("网关坏"), iter([chunk])])
    msg, usage = llm.chat_stream(
        messages=[{"role": "user", "content": "hi"}],
        show_thinking=False, on_chunk=lambda kind, text: None)
    assert msg["content"] == "你好"
    assert len(llm._clients["dead"].chat.completions.calls) == 3


def test_breaker_opens_after_streak(monkeypatch):
    """熔断闸刀：通道连续 3 次通道级失败 → 坐冷板凳——第 4 次调用直接跳过它
    （重试风暴的解药：不再每次 chat 都从头撞死通道）"""
    import openai
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    chs = [
        {"name": "dead", "base_url": "http://x", "api_key": "k", "models": ["m1"]},
        {"name": "alive", "base_url": "http://y", "api_key": "k", "models": ["m2"]},
    ]
    _install(monkeypatch, chs, [openai.APIConnectionError(message="连不上", request=None),
                                 SimpleNamespace(content="OK")])
    for _ in range(3):                     # 3 次调用 × 1 模型 = 3 次通道级失败
        llm.chat(messages=[{"role": "user", "content": "hi"}])
    assert llm._breaker_open("dead")
    calls_before = len(llm._clients["dead"].chat.completions.calls)
    out = llm.chat(messages=[{"role": "user", "content": "hi"}])   # 第 4 次
    assert out.content == "OK"
    # dead 被熔断跳过：一次都没碰（冷板凳的意义）；alive 接了第 4 单
    assert len(llm._clients["dead"].chat.completions.calls) == calls_before
    assert len(llm._clients["alive"].chat.completions.calls) == 4


def test_breaker_resets_on_success(monkeypatch):
    """半开复位：通道失败 2 次（未到熔断线）→ 一次成功 → 账清零"""
    import openai
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    chs = [{"name": "wobble", "base_url": "http://x", "api_key": "k", "models": ["m1"]}]
    _install(monkeypatch, chs, [openai.APIConnectionError(message="连不上", request=None)])
    for _ in range(2):
        try:
            llm.chat(messages=[{"role": "user", "content": "hi"}])
        except openai.APIConnectionError:
            pass
    assert llm._BREAKER["wobble"]["fails"] == 2
    llm._clients["wobble"].chat.completions.behavior = SimpleNamespace(content="OK")
    assert llm.chat(messages=[{"role": "user", "content": "hi"}]).content == "OK"
    assert llm._BREAKER["wobble"]["fails"] == 0        # 成功复位


def test_all_channels_broken_fails_closed(monkeypatch):
    """全通道熔断 → fail-closed 明报（不许闷头硬试，也不许静默吞）"""
    chs = [{"name": "a", "base_url": "http://x", "api_key": "k", "models": ["m1"]},
           {"name": "b", "base_url": "http://y", "api_key": "k", "models": ["m2"]}]
    _install(monkeypatch, chs, [SimpleNamespace(content="OK")] * 2)
    llm._BREAKER.update({n: {"fails": 9, "until": time.time() + 60} for n in ("a", "b")})
    with pytest.raises(RuntimeError, match="全通道熔断"):
        llm.chat(messages=[{"role": "user", "content": "hi"}])
    assert len(llm._clients["a"].chat.completions.calls) == 0   # 一个都没硬试
