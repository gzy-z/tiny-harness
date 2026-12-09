"""test_casebook.py — 病历库分诊/归档哨兵（Day19 处方化三刀：摘要化/症状匹配/质量门）

手术台测试不碰网络：llm.py import 门槛需要三个环境变量，垫假砖通过。
"""

import os

os.environ.setdefault("LLM_API_KEY", "test-dummy")
os.environ.setdefault("LLM_BASE_URL", "http://localhost:9")
os.environ.setdefault("LLM_MODEL", "test-model")

import debug_agent  # noqa: E402


def _crash(msg):
    return f'Traceback (most recent call last):\n  File "worker.py", line 9\nValueError: {msg}'


# ---------- 归档端（save_casecard） ----------

def test_save_card_extracts_prescription_line(tmp_path, monkeypatch):
    """结案答案里的「处方：」行被提取进处方段"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 5 数据格式非法"),
                              "修好了，单批容错。\n处方：单批 try/except，坏批 continue")
    text = next(tmp_path.glob("*.md")).read_text(encoding="utf-8")
    head = text.split("## 症状")[0]
    assert "## 处方（复诊只读这段）" in head
    assert "单批 try/except，坏批 continue" in head
    assert "（未结案" not in head


def test_save_card_marks_exhausted_as_unfinished(tmp_path, monkeypatch):
    """圈数耗尽的答案标未结案——没验证的处方不进机器通道"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 7 上游返回空列表"),
                              "(圈数耗尽。阶段性发现：\n……勿从零重做)")
    text = next(tmp_path.glob("*.md")).read_text(encoding="utf-8")
    assert "（未结案：圈数耗尽" in text.split("## 症状")[0]


def test_save_card_no_overwrite_same_minute(tmp_path, monkeypatch):
    """同分钟归档两张同病种卡：加序号防互相覆盖"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 9 配置缺失"), "处方：A 刀")
    debug_agent.save_casecard("worker.py", _crash("批次 9 配置缺失"), "处方：B 刀")
    assert len(list(tmp_path.glob("*.md"))) == 2


# ---------- 分诊端（load_casebook） ----------

def test_loader_matches_symptom_and_returns_prescription_only(tmp_path, monkeypatch):
    """症状重合多的卡胜出；只带回处方一行，不是全文（3× 负优化的解药）"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 5 数据格式非法"), "处方：单批容错")
    debug_agent.save_casecard("worker.py", _crash("批次 9 配置缺失"), "处方：raise 挪进 try")
    rx = debug_agent.load_casebook(_crash("批次 9 配置缺失"))
    assert rx == "raise 挪进 try"
    assert "## " not in rx and "症状" not in rx   # 全文一个字都不许混进来


def test_loader_skips_unfinished_cards(tmp_path, monkeypatch):
    """分数最高的卡若未结案：跳过，落到次优结案卡"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 9 配置缺失"),
                              "(圈数耗尽。阶段性发现：)")
    debug_agent.save_casecard("worker.py", _crash("批次 9 配置缺失"),
                              "处方：raise 挪进 try")
    assert debug_agent.load_casebook(_crash("批次 9 配置缺失")) == "raise 挪进 try"


def test_loader_skips_undigitized_old_cards(tmp_path, monkeypatch):
    """没做数字化的旧格式卡（无处方段）不注入"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    (tmp_path / "BC00000001_ValueError.md").write_text(
        "# 病例\n\n## 症状（报错栈末段）\n```\nValueError: 批次 9 配置缺失\n```\n",
        encoding="utf-8")
    assert debug_agent.load_casebook(_crash("批次 9 配置缺失")) is None


def test_loader_silent_on_weak_match(tmp_path, monkeypatch):
    """D组字据：弱匹配（只撞到"批次"一个泛词）不注入——疑似病例不进处方通道。
    注意：若有人把 MIN_SYMPTOM_OVERLAP 调到 1，这只哨兵会红——降阈值=给方向存疑的处方开门，需人工复核"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 5 数据格式非法"), "处方：单批容错")
    assert debug_agent.load_casebook(_crash("批次 9 配置缺失")) is None  # score 1 < 2：闭嘴


def test_loader_boundary_score_two_injects(tmp_path, monkeypatch):
    """阈值边界：症状词重合恰好 = 2（批次、9）仍注入"""
    monkeypatch.setattr(debug_agent, "CASEBOOK", tmp_path)
    debug_agent.save_casecard("worker.py", _crash("批次 9 配置缺失"), "处方：边界卡")
    rx = debug_agent.load_casebook("Traceback...\nValueError: 批次 9 上游超时")
    assert rx == "边界卡"      # 撞到"批次"+"9"两个词 = 2 ≥ 阈值


def test_casebook_anchored_absolute():
    """病历库绝对锚定：外来猎物 cwd（prey 目录）下运行也不迷路（Day24 接飞轮）"""
    import debug_agent
    assert debug_agent.CASEBOOK.is_absolute()
    assert debug_agent.CASEBOOK.parts[-2:] == ("notes", "bugcases")
