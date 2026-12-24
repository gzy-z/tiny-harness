"""test_selfcheck.py —— Agent 自体检探针（用调试 Agent 的规矩审它自己的武器库）。

自检方法论（day21 三盲区课的直接应用）：调试 Agent 是"让指控消失"的律师，
不能自诊——体检不存在，但检察官可以雇佣。本文件 = 检察官的指控书：
每只探针瞄准一处审计时发现的潜伏病灶（测试没告状 / 裁判盲区 / 仪器缺陷）。

故意不进 pytest.ini testpaths：杀完绿了再晋升为正式哨兵（哨兵看守裁判）。
"""

import os

# 手术台不碰网络：llm.py import 门槛需要三个环境变量，垫假砖（test_casebook 同款）
os.environ.setdefault("LLM_API_KEY", "test-dummy")
os.environ.setdefault("LLM_BASE_URL", "http://localhost:9")
os.environ.setdefault("LLM_MODEL", "test-model")


def test_is_green_rejects_empty_collection():
    """裁判盲区：空收集不是绿——"no tests ran" 意味着什么都没验证，不许判绿"""
    import debug_agent
    assert debug_agent.is_green("no tests ran in 0.01s") is False
    # 反向钉住：真绿照旧放行
    assert debug_agent.is_green("42 passed in 3.20s") is True


def test_str_replace_on_crlf_file(tmp_path):
    """仪器缺陷：CRLF 文件上，read_file 给模型看的视图剥掉了 \\r——
    模型按视图构造的多行 old 在原文件里匹配不上（Windows 全境雷）"""
    from tools import read_file, str_replace
    f = tmp_path / "crlf.txt"
    f.write_bytes("alpha\r\nbeta\r\n".encode("utf-8"))
    shown = read_file(str(f))                    # 模型视角：无 \\r
    assert "alpha" in shown and "\r" not in shown
    out = str_replace(str(f), "alpha\nbeta", "ALPHA\nBETA")   # 模型会这样下刀
    assert "手术成功" in out, f"CRLF 文件上按模型视图替换失败: {out}"
    assert b"ALPHA" in f.read_bytes()


def test_run_command_gate_fails_closed():
    """确认门安全缺陷：无终端上下文拿不到 y 时——必须默认拒绝（fail-closed），
    不许把异常炸出去。确认门拿不到确认 = 拒绝，而不是放行或崩溃"""
    from tools import run_command
    out = run_command("del 不存在的文件")        # 危险词触发确认门
    assert any(k in out for k in ("拒绝", "确认", "无法")), f"门炸了或没拒绝: {out!r}"
    assert not out.startswith("[退出码"), "门失效：命令真的执行了"


# ---------- 下刀时机护栏（E菜）：227 验尸结论的防回归哨兵 ----------

def test_guardrail_fires_on_wandering():
    """漫游检测：累计读 ≥10 次且零修改 → 触发收敛提示（一次性）"""
    import debug_agent
    g = debug_agent._guardrail_factory()
    assert g({"read_file": 9}) is None                       # 9 次未到线：不拦
    nudge = g({"read_file": 8, "grep": 2, "list_dir": 1})    # 11 次零写：触发
    assert nudge and "护栏" in nudge and "str_replace" in nudge
    assert g({"read_file": 99, "grep": 99}) is None          # 只触发一次，不唠叨


def test_guardrail_silent_when_knife_down():
    """已动刀不拦：读了 50 处但下过一刀 = 手术路径，护栏闭嘴"""
    import debug_agent
    g = debug_agent._guardrail_factory()
    assert g({"read_file": 50, "str_replace": 1}) is None


def test_guardrail_counts_writes_including_failed():
    """写工具账本含 write_file 与 str_replace 两把刀"""
    import debug_agent
    g = debug_agent._guardrail_factory()
    assert g({"grep": 20, "write_file": 1}) is None          # write_file 也算动刀


# ---------- 第二道护栏：刀口预算（治"下多稳"——第一道治"何时下刀"）----------

def test_knife_guardrail_ignores_pre_knife(monkeypatch):
    """未动刀不管：还没下刀是第一道护栏的辖区，刀口护栏闭嘴"""
    import debug_agent
    monkeypatch.setattr(debug_agent, "_diff_lines", lambda: 999)
    g = debug_agent._knife_guardrail_factory()
    assert g({"read_file": 50}) is None


def test_knife_guardrail_fires_over_budget(monkeypatch):
    """动刀后 diff 超预算 → 触发（含回退指引，一次性）"""
    import debug_agent
    monkeypatch.setattr(debug_agent, "_diff_lines", lambda: 13)
    g = debug_agent._knife_guardrail_factory()
    nudge = g({"str_replace": 1})
    # 回退建议必须落在 Agent 能力圈内（白名单无 run_command——git checkout 是空头支票）
    assert nudge and "刀口护栏" in nudge and "str_replace" in nudge
    assert "checkout" not in nudge
    assert g({"str_replace": 5}) is None          # 一次性


def test_knife_guardrail_silent_within_budget(monkeypatch):
    """动刀但 diff 在预算内 = 手术正常，不打扰"""
    import debug_agent
    monkeypatch.setattr(debug_agent, "_diff_lines", lambda: 12)
    g = debug_agent._knife_guardrail_factory()
    assert g({"str_replace": 3}) is None


def test_round_policies_first_fire_wins():
    """组合器先触发先赢：一轮只注入一条提示，两道护栏不互相踩"""
    import debug_agent
    on_round = debug_agent._round_policies(debug_agent._guardrail_factory,
                                           debug_agent._knife_guardrail_factory)
    # 只满足第一道条件（读多零写）→ 第一道的提示
    nudge = on_round({"read_file": 20})
    assert "护栏" in nudge and "尚未做任何修改" in nudge
    # 两道都满足不了时 → None
    assert on_round({"read_file": 2}) is None


# ---------- 自测第四轮（12-15）：防污染门全覆盖 + 处方去重 + 坏值防御 ----------

def test_casecard_gate_covers_all_archive_paths(tmp_path, monkeypatch):
    """防污染门设在 save_casecard 本体：watch_mode 的归档也必须被挡
    （自测抓的洞——原门只挡 _archive_kill，监督模式漏在外面）"""
    import debug_agent
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    monkeypatch.setenv("TINYHARNESS_NO_CASEBOOK", "1")
    card, status = debug_agent.save_casecard("w.py", "ValueError: x", "修好了\n处方：改 A 行")
    assert card is None and "防污染" in status
    assert not list(tmp_path.glob("*.md"))            # 一个文件都没写


def test_casecard_no_duplicate_prescription(tmp_path, monkeypatch):
    """处方只出现一次：answer 尾部的处方行要剥掉（自测抓的复读 wart）"""
    import debug_agent
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    monkeypatch.delenv("TINYHARNESS_NO_CASEBOOK", raising=False)
    answer = "根因是 X。\n处方：改 A 行的判断"
    card, status = debug_agent.save_casecard("a.py", "KeyError: k", answer)
    text = card.read_text(encoding="utf-8")
    assert text.count("改 A 行的判断") == 1            # 提取段一处，原文已剥干净
    assert "处方：改" not in text                       # 完整复盘段不带处方行
    assert "## 处方" in text


def test_env_int_bad_value_falls_back(monkeypatch):
    """KNIFE_BUDGET 坏值回落默认不崩（自测抓的裸奔：非数字 ValueError）"""
    import debug_agent
    monkeypatch.setenv("TINYHARNESS_KNIFE_BUDGET", "六")
    assert debug_agent._env_int("TINYHARNESS_KNIFE_BUDGET", 12) == 12
    monkeypatch.setenv("TINYHARNESS_KNIFE_BUDGET", "6")
    assert debug_agent._env_int("TINYHARNESS_KNIFE_BUDGET", 12) == 6
    monkeypatch.delenv("TINYHARNESS_KNIFE_BUDGET", raising=False)
    assert debug_agent._env_int("TINYHARNESS_KNIFE_BUDGET", 12) == 12


# ---------- #6 改进版：症状模式专用护栏（逼先写复现测试） ----------

def test_repro_guardrail_fires_before_repro_exists(monkeypatch, tmp_path):
    """读 ≥8 且 test_repro.py 不存在 → 两段式强提示（第一段含 write_file 指令）。
    chdir 干净目录：项目根下就有哨兵 test_repro.py（早期靶场遗留），
    不 chdir 护栏会误判"阶段一已完成"——哨兵自己先踩了这坑"""
    import debug_agent
    from pathlib import Path
    monkeypatch.chdir(tmp_path)
    g = debug_agent._repro_guardrail_factory()
    assert g({"read_file": 7}) is None                       # 7 次未到线
    n1 = g({"read_file": 6, "grep": 3})                      # 9 次：第一段
    assert n1 and "症状护栏" in n1 and "write_file" in n1 and "test_repro.py" in n1
    n2 = g({"grep": 20})                                     # 继续：最后警告段
    assert n2 and "最后警告" in n2


def test_repro_guardrail_silent_after_repro_exists(monkeypatch, tmp_path):
    """复现测试已立 = 阶段一完成，护栏闭嘴（让位给刀口护栏管阶段二）"""
    import debug_agent
    from pathlib import Path
    monkeypatch.chdir(tmp_path)
    (tmp_path / "test_repro.py").write_text("def test_x():\n    assert True\n", encoding="utf-8")
    g = debug_agent._repro_guardrail_factory()
    assert g({"read_file": 99, "grep": 99}) is None


def test_repro_guardrail_accepts_tests_dir(monkeypatch, tmp_path):
    """双口径：复现测试写进 tests/ 也算阶段一完成（267 实战——Agent 按项目
    惯例写 tests/test_repro.py，单口径把修好的病误判成未复现）"""
    import debug_agent
    from pathlib import Path
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_repro.py").write_text("def test_x():\n    assert True\n", encoding="utf-8")
    g = debug_agent._repro_guardrail_factory()
    assert g({"read_file": 99}) is None


def test_symptom_prompt_requires_negative_case():
    """负例要求锁进 PROMPT（防未来改词时丢掉——#6 最后一档的回归锚）"""
    import debug_agent
    assert "负例" in debug_agent.SYMPTOM_PROMPT
    assert "放宽过头" in debug_agent.SYMPTOM_PROMPT


def test_symptom_lines_subtests_dialect():
    """症状提取兼容 SUBFAILED（第4枪：矿机修了正则、debug_agent 症状提取
    同族漏网——star run 卡的症状段曾是模板废话）"""
    import debug_agent
    report = "FAILED tests/a.py::t1 - assert\nSUBFAILED(path='d/', pattern='d/***/') tests/a.py::t2\nok line\n"
    lines = [l.strip()[:140] for l in report.split("\n")
             if l.strip().startswith(("FAILED", "SUBFAILED"))]
    assert len(lines) == 2 and "SUBFAILED" in lines[1]


# ---------- 假设树 scratchpad（缺点 #6：Day30） ----------

def test_note_hypothesis_state_machine():
    """状态机三态：新增 → 更新（同 content 改状态）→ 视图分组（候选/已排除）"""
    import debug_agent
    debug_agent._HYPOTHESES.clear()
    r1 = debug_agent.note_hypothesis("terminal star run 漏内部目录", "active")
    assert "候选假设" in r1 and "漏内部目录" in r1
    r2 = debug_agent.note_hypothesis("反斜杠处理有误", "ruled_out")
    assert "已排除" in r2 and "反斜杠" in r2
    # 同 content 更新（不新增条目）
    debug_agent.note_hypothesis("terminal star run 漏内部目录", "confirmed")
    assert len(debug_agent._HYPOTHESES) == 2
    view = debug_agent._hypotheses_view()
    assert "[confirmed]" in view and "✗ 反斜杠" in view
    debug_agent._HYPOTHESES.clear()      # 清场：不污染其它用例


def test_hypothesis_guardrail_branches(monkeypatch):
    """假设护栏三分支：空清单+读6触发 / 有清单不唠叨 / NO_SCRATCHPAD 旁路"""
    import debug_agent
    debug_agent._HYPOTHESES.clear()
    g = debug_agent._hypothesis_guardrail_factory()
    assert g({"read_file": 3, "grep": 2}) is None            # 读不够：静默
    fired = g({"read_file": 4, "grep": 3})                   # 读够 7 且清单空
    assert fired is not None and "候选病因" in fired
    debug_agent._HYPOTHESES.append({"content": "x", "status": "active"})
    g2 = debug_agent._hypothesis_guardrail_factory()
    assert g2({"read_file": 99, "grep": 99}) is None         # 有清单：闭嘴
    debug_agent._HYPOTHESES.clear()
    monkeypatch.setenv("TINYHARNESS_NO_SCRATCHPAD", "1")
    g3 = debug_agent._hypothesis_guardrail_factory()
    assert g3({"read_file": 99, "grep": 99}) is None         # 开关旁路
    monkeypatch.delenv("TINYHARNESS_NO_SCRATCHPAD")


def test_arm_debug_tools_idempotent_and_switch(monkeypatch):
    """菜单幂等（重复 arm 不膨胀）+ scratchpad 开关注册行为"""
    import debug_agent
    from tools import TOOL_FUNCS
    n_before = len(debug_agent.DEBUG_TOOLS)
    debug_agent._arm_debug_tools()
    debug_agent._arm_debug_tools()                            # 二次 arm
    assert len(debug_agent.DEBUG_TOOLS) == n_before + 1       # 只 +1（note_hypothesis）
    assert TOOL_FUNCS.get("note_hypothesis") is debug_agent.note_hypothesis
    monkeypatch.setenv("TINYHARNESS_NO_SCRATCHPAD", "1")
    debug_agent.DEBUG_TOOLS[:] = [t for t in debug_agent.DEBUG_TOOLS
                                  if t["function"]["name"] != "note_hypothesis"]
    debug_agent._arm_debug_tools()
    assert not any(t["function"]["name"] == "note_hypothesis"
                   for t in debug_agent.DEBUG_TOOLS)          # 开关关：菜单不挂
    monkeypatch.delenv("TINYHARNESS_NO_SCRATCHPAD")


# ---------- Day32 Agent 更新三靶（子Agent/通用护栏/无人值守） ----------

def test_recon_converge_guardrail():
    """子 Agent 调研收敛护栏（三问实测：spawn 两轮 8 圈无产出——读到上头不收尾）"""
    import subagent
    g = subagent._recon_converge_factory()
    assert g({'read_file': 3}) is None
    nudge = g({'read_file': 4, 'list_dir': 2})
    assert nudge and '立即停止探索' in nudge
    assert g({'read_file': 99}) is None          # 只触发一次


def test_answer_nudge_guardrail_import_safe():
    """通用回答推把护栏 + agent.py import 安全（__main__ 守卫——
    曾无守卫：from agent import 直接触发 REPL 的 input 循环 EOFError）"""
    import agent
    g = agent._answer_nudge_factory()
    assert g({'read_file': 3, 'grep': 1}) is None
    n = g({'read_file': 4, 'grep': 2})
    assert n and '结论性回答' in n
    assert g({'read_file': 99}) is None


def test_run_command_unattended_mode(monkeypatch):
    """无人值守静默拒：TINYHARNESS_UNATTENDED=1 时危险命令不 input 直接拒，
    文案指路只读工具（fail-closed 哲学不破：无人 ≠ 放行）"""
    import os, tools
    monkeypatch.setenv('TINYHARNESS_UNATTENDED', '1')
    r = tools.run_command('del important.txt')
    assert '无人值守模式' in r and '拒绝' in r and '只读工具' in r


def test_draft_guardrail_branches():
    """动笔护栏（#732 复杂度墙：36 圈零动笔的规划瘫痪——给方法不给命令）"""
    from debug_agent import _draft_guardrail_factory
    g = _draft_guardrail_factory()
    assert g({'read_file': 8, 'grep': 3}) is None           # 读不够：静默
    n = g({'read_file': 9, 'grep': 4})                      # 读 13 零写：触发
    assert n and '分段计划' in n and '骨架' in n
    assert g({'read_file': 99}) is None                     # 只触发一次
    g2 = _draft_guardrail_factory()
    assert g2({'read_file': 20, 'str_replace': 1}) is None  # 已动笔：不唠叨


def test_compress_between_rounds_structure():
    """轮间压缩（#732 四杀验尸的结构修）：system/首报告保留+中段换浓缩+
    fail-open（压缩失败保原文——压缩是增益不是依赖）"""
    from debug_agent import _compress_between_rounds
    msgs = [
        {"role": "system", "content": "SYS"},
        {"role": "user", "content": "REPORT"},
        {"role": "assistant", "content": "blob"},
        {"role": "tool", "content": "x" * 5000},
    ]
    out = _compress_between_rounds(msgs, summarizer=lambda d: "浓缩结论")
    assert out[0]["content"] == "SYS" and out[1]["content"] == "REPORT"
    assert len(out) == 3 and "浓缩结论" in out[2]["content"]
    out2 = _compress_between_rounds(msgs, summarizer=lambda d: None)
    assert out2 == msgs                       # fail-open
