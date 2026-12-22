"""test_golden.py — 判定器元测试：金标准对照集（Day30）

背景（Day29 四层病因的教训）：判定器自身的 bug（溯源闸 v1 错位）没有元测试
拦截，靠 #479/#295 双冤案暴露。哨兵是"每冤案一个补丁"，本文件是系统性防护：
**用人工验收过的快照对照判定器，防未来改动引入回归**（ID 归一化式的改动
如果再犯，这里红）。

防自举悖论铁律：金标准必须是人工验收过的数据，不是判定器自己的输出
（否则判定器 bug 自愈循环：提取→存金标准→对照自己=永远通过）。

三层：
  L1 真实输出样本   bench/golden/real_pytest_lines.txt（复杀 hunt.log 抄录）
  L2 冤案卷宗       bench/golden/{479,295,506}_patch.txt + 父版（arm 存档抄录）
  L3 判定快照对照   bench/tasks 5 任务现场提取 vs manifest 人工验收指控集

已知隐性口径（冻结记录，未来改进须显式翻案）：
  - 参数化 ID 含空格时 \S+ 截断（test_naturaltime[test_input29-7,995 years…]
    → 提取为 …[test_input29-7,995）——装弹/终审/溯源同口径自洽，未致冤案；
    两个 case 若前缀相同会撞键（潜在改进：完整 ID 解析）
  - FAILED 行的路径分隔符跨任务可正可反（humanize 正 / tabulate 反，同一台
    机器同一次复杀）——归一化（Day29 第六修）是唯一稳口径
  - SUBFAILED 行实测也输出反斜杠——病根是跨来源方言而非 subtests 插件
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
GOLDEN = ROOT / "bench" / "golden"
TASKS = ROOT / "bench" / "tasks"
sys.path.insert(0, str(ROOT))
import prey_batch  # noqa: E402


def _golden(name):
    p = GOLDEN / name
    if not p.exists():
        pytest.skip(f"金标准文件缺失：{p}")
    return p.read_text(encoding="utf-8", errors="replace")


# ---------------- L1：真实输出样本 ----------------

def test_extract_failed_real_lines_golden():
    """L1 金标准：复杀 hunt.log 抄录的 14 行真实 pytest 输出（四生态方言）。
    期望值人工从原文推导（含空格截断与重复 ID——判定器当前真值行为）。"""
    text = _golden("real_pytest_lines.txt")
    got = prey_batch.extract_failed(text)
    # 人工推导（逐行核对 real_pytest_lines.txt）：
    # extract_failed 先收全部 FAILED 段再收 SUBFAILED 段（输出顺序 ≠ 输入顺序）
    # tabulate FAILED 4 条（反斜杠归一）→ humanize FAILED 4 条（正斜杠、空格截断）
    # → SUBFAILED 4 条（反斜杠归一、同 ID 重复）→ more-itertools 2 条
    # （方言第四态：嵌套 tuple 参数，平衡括号解析）
    expect = [
        "test/test_output.py::test_simple_headerless_with_sep_line_with_padding_in_tablefmt",
        "test/test_output.py::test_github",
        "test/test_output.py::test_github_multiline",
        "test/test_output.py::test_github_with_colalign",
        "tests/test_time.py::test_naturaltime[test_input29-7,995",         # 空格截断
        "tests/test_time.py::test_naturaltime[test_input30-2,192",
        "tests/test_time.py::test_precisedelta_multiple_units[val13-seconds-2,191",
        "tests/test_time.py::test_naturaltime[test_input29-7,995",
        "tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c",   # ×4
        "tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c",
        "tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c",
        "tests/test_06_gitignore.py::GitIgnoreSpecIssue137Test::test_c",
        "tests/test_more.py::NumericRangeTests::test_eq_above_maxsize",    # 第四态
        "tests/test_more.py::NumericRangeTests::test_hash_above_maxsize",
    ]
    assert got == expect


def test_is_green_death_forms():
    """L1 金标准：判绿的三种死形态（事故三/四的卷宗回放）——空收集不是绿。"""
    from debug_agent import is_green
    assert not is_green("no tests ran in 0.01s")           # 空收集 ≠ 绿
    assert not is_green("")                                # 哑火（stdout 空）
    assert not is_green("FAILED tests/x.py::t - assert")  # 红不是绿（大写行首）
    assert is_green("3 passed in 0.1s")                    # 真绿
    assert not is_green("ERROR: usage: pytest")            # 引擎没点火
    assert not is_green("SUBFAILED(path='a/') tests/x.py::t")   # subtest 失败
    assert not is_green("1 failed, 3 passed in 0.1s")      # 摘要计数
    # 全跳过=零验证（Day32 自测陷阱一咬雷：skip 掩护型假痊愈——
    # is_green 曾判绿致第 0 轮 0 token 早退"宣布修好"）
    assert not is_green("2 skipped in 0.1s")               # 全 skip
    assert not is_green("1 skipped in 0.02s")              # 单 skip 无 passed
    assert is_green("5 passed, 2 skipped in 0.1s")         # 部分 skip 不误伤
    # 误伤防御（形态修的收益钉死）：fail/error 命名的测试通过不许误判红
    assert is_green("tests/test_failed_case.py::test_error_handling PASSED\n"
                    "2 passed in 0.1s")


# ---------------- L2：冤案卷宗（真 patch + 真父版） ----------------

def _touched_golden(case, with_parent):
    patch = _golden(f"{case}_patch.txt")
    commit = {"files": [{"filename": "tests/test_time.py", "patch": patch}]}
    parent_texts = {}
    if with_parent:
        parent_texts["tests/test_time.py"] = _golden(f"{case}_parent_test_time.py")
    return prey_batch._touched_tests(commit, parent_texts)


def test_touched_479_vindication():
    """L2 冤案卷宗 #479（Day29 双冤案之一，v2 AST 行域平反）：
    真实 patch + 真实父版 → 必须含 case 的真函数（指控命中 → 平反）。"""
    t = _touched_golden("479", with_parent=True)
    assert "test_naturaltime" in t
    assert "test_precisedelta_multiple_units" in t


def test_touched_295_vindication():
    """L2 冤案卷宗 #295（Day29 双冤案之二）：真实数据必须含 test_naturaldelta。"""
    t = _touched_golden("295", with_parent=True)
    assert "test_naturaldelta" in t


def test_touched_506_defense_line():
    """L2 防线卷宗 #506（Day27 真顺路红）：无父版退 v1，提取 test_at_time——
    指控 test_until_time 与之零交集 → 溯源闸必须依然拦截（v2 宽松不许放走）。"""
    patch = _golden("506_patch.txt")
    commit = {"files": [{"filename": "test_schedule.py", "patch": patch}]}
    t = prey_batch._touched_tests(commit)          # 无父版 → v1 退路
    assert t == {"test_at_time"}
    assert not any(re.search(rf"{re.escape(x)}\b", "test_schedule.py::test_until_time")
                   for x in t)


# ---------------- L3：判定快照对照（现场提取 vs 人工验收指控集） ----------------

L3_TASKS = ["pathspec-starrun",     # SUBFAILED 方言（18 指控）
            "tabulate-align",       # 反斜杠 FAILED（4 指控）
            "humanize-479",         # src 布局正斜杠 + 空格截断（3 指控）
            "parse-227",            # 平铺单红（1 指控）
            "tabulate-408"]         # 双测试文件（3 指控）


@pytest.mark.parametrize("tid", L3_TASKS)
def test_extract_failed_vs_manifest_golden(tid):
    """L3 金标准：现场跑快照提取失败 ID vs manifest 指控集（装弹时人工验收过）。
    两集合必须全等——判定器输出对历史验收值零漂移（ID 归一化式回归在此红）。"""
    manifest = json.loads((TASKS / tid / "task.json").read_text(encoding="utf-8"))
    repo = TASKS / tid / "repo"
    if not repo.is_dir():
        pytest.skip(f"快照缺失：{repo}")
    env = prey_batch._task_env(repo, bytecode_lock=True)
    ids = []
    for t in manifest["tests"]:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-o", "addopts=",
                            "-p", "no:cacheprovider", t],
                           cwd=repo, text=True, capture_output=True, env=env,
                           timeout=120)
        out = r.stdout or ""
        # 前置：引擎必须活着（死了是环境回归，不是判定器回归）
        assert not any(sig in out for sig in
                       ("unrecognized arguments", "no tests ran", "ERROR: usage",
                        "error during collection", "ERROR: collecting")), \
            f"{tid} 引擎没点火——环境回归，先修环境再谈判定器"
        ids += prey_batch.extract_failed(out)
    assert set(ids) == set(manifest["accusations"]), \
        f"{tid} 判定器输出漂移：现场 {set(ids) ^ set(manifest['accusations'])}"
