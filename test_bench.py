"""test_bench.py — 静态任务集跑台自检哨兵

缺点清单#4：判绿和持久化本身没人验——这周三跤全是这一族（引擎没
点火×2 / rmtree 吞错 / json 没 import）。本文件把跑台的关键判定逻辑
纳入哨兵体系：verify 三态、成绩落盘往返、双口径报表。不跑真猎杀
（不花 LLM token）。

其中 test_verify_engine_dead 是事故三的回归哨兵：ini 注入 --cov
让引擎起不来时，必须判 BROKEN 而不是"全绿"。
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench import run as bench_run          # bench/run.py：顶层无副作用，main 只在 __main__ 跑

BUGGY = "def add(a, b):\n    return a - b\n"          # 雷：减法冒充加法
FIXED = "def add(a, b):\n    return a + b\n"
TEST = "from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"


@pytest.fixture
def bench_env(tmp_path, monkeypatch):
    """把跑台的 BENCH/WORK/REPORT 全部指向 tmp——真目录零接触"""
    monkeypatch.setattr(bench_run, "BENCH", tmp_path / "bench")
    monkeypatch.setattr(bench_run, "WORK", tmp_path / "work")
    monkeypatch.setattr(bench_run, "REPORT", tmp_path / "report.md")
    return tmp_path


def _mk_task(bench_env, tid="demo", *, source=BUGGY, accusations=("test_calc.py::test_add",),
             pyproject=None, test_source=TEST):
    repo = bench_env / "bench" / "tasks" / tid / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    (repo / "calc.py").write_text(source, encoding="utf-8")
    (repo / "test_calc.py").write_text(test_source, encoding="utf-8")
    manifest = {"id": tid, "tests": ["test_calc.py"], "accusations": list(accusations),
                "issue": "demo", "repo": "demo/demo"}
    if pyproject:
        (repo / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    return tid, manifest


def test_verify_ok(bench_env):
    """快照带雷 + 指控集精确命中 → OK（体检的基本盘）"""
    tid, m = _mk_task(bench_env)
    assert bench_run.verify_one(tid, m)[0] == "OK"


def test_verify_broken_mine_gone(bench_env):
    """雷被治好（快照全绿）→ BROKEN：数据集烂掉的死法之一"""
    tid, m = _mk_task(bench_env, source=FIXED)
    status, note = bench_run.verify_one(tid, m)
    assert status == "BROKEN" and "雷没了" in note


def test_verify_drift_mine_missing(bench_env):
    """指控集记了个现场不红的 id → DRIFT（雷失效分支：指控没红 = 雷没了或被修了）"""
    tid, m = _mk_task(bench_env, accusations=("test_calc.py::test_ghost",))
    status, note = bench_run.verify_one(tid, m)
    assert status == "DRIFT" and "雷失效" in note


def test_verify_drift_new_red(bench_env):
    """现场红多于指控记录 → DRIFT（快照漂移分支：多了没记账的新红）"""
    two_reds = TEST + "\n\ndef test_add2():\n    assert add(2, 2) == 5\n"
    tid, m = _mk_task(bench_env, test_source=two_reds)
    status, note = bench_run.verify_one(tid, m)
    assert status == "DRIFT" and "快照漂移" in note


def test_verify_engine_dead(bench_env):
    """事故三回归哨兵：引擎没跑 ≠ 绿。verify 的 pytest 自带 -o addopts=（事故三
    修法），ini 注入路线天然免疫——这里用 collection error 触发同一判定：
    测试 import 不存在的模块 → 收集失败 → no tests ran → 必须判 BROKEN，
    当年六脉全冤判"父提交不犯这病"，就是"引擎死亡"缺了分诊位。"""
    dead = "import not_exist_module\n\n\ndef test_add():\n    assert True\n"
    tid, m = _mk_task(bench_env, test_source=dead)
    status, note = bench_run.verify_one(tid, m)
    assert status == "BROKEN" and "引擎" in note


def test_runs_roundtrip(bench_env):
    """成绩落盘往返：_save_run 写 → _load_runs 读 → 分毫不差（json 没 import 的那跤的回归）"""
    bench_run.WORK.mkdir(parents=True)
    bench_run._save_run("demo", "demo issue", {"tokens": 123, "verdict": "PASS", "note": "x"})
    bench_run._save_run("demo", "demo issue", {"tokens": 456, "verdict": "FAIL(1红)", "note": "y"})
    loaded = bench_run._load_runs()
    assert loaded["demo"]["issue"] == "demo issue"
    assert [r["tokens"] for r in loaded["demo"]["runs"]] == [123, 456]
    assert [r["verdict"] for r in loaded["demo"]["runs"]] == ["PASS", "FAIL(1红)"]


def test_report_dual_metrics(bench_env):
    """双口径报表：任务级判定（任一轮绿）与轮次通过率分开报——方差不许被任务级数字吃掉"""
    rows = {
        "demo": {"issue": "demo",
                 "runs": [{"tokens": 100, "verdict": "FAIL(1红)", "note": "无改动"},
                          {"tokens": 200, "verdict": "PASS", "note": "1 file changed"}]},
        "demo2": {"issue": "demo2",
                  "runs": [{"tokens": 300, "verdict": "PASS", "note": "1 file changed"}]},
    }
    bench_run.write_report(rows, "run")
    text = bench_run.REPORT.read_text(encoding="utf-8")
    assert "任务级判定：2/2" in text          # demo 靠第二轮 PASS 翻盘
    assert "轮次通过率：2/3" in text          # 但轮次账不认翻盘，2/3 就是 2/3


def test_collateral_verdict_pure():
    """全量终审判定（纯函数）：指控转绿 + 全量红 ⊆ 基线才 PASS；新红 = 误伤"""
    from bench import run as bench_run
    base = ["test_parse.py::t1"]
    # 指控绿 + 无新红（全量红 ⊆ 基线）→ PASS，误伤清单空
    v, c = bench_run._collateral_verdict("PASS", [], base)
    assert v == "PASS" and c == []
    # 指控绿 + 基线外新红 → FAIL(误伤)
    v, c = bench_run._collateral_verdict("PASS", base + ["test_bugs.py::t5"], base)
    assert v == "FAIL(误伤1)" and c == ["test_bugs.py::t5"]
    # hunt 本身 FAIL → 原样（不越权改判）
    v, c = bench_run._collateral_verdict("FAIL(1红)", base, base)
    assert v == "FAIL(1红)" and c is None


def test_gold_lines_calibration():
    """任务级预算的标定基准：金刀行数 = patch 的 +/- 行数和（文件头不算）"""
    from bench import run as bench_run
    m = {"gold_patch": "@@ -1,2 +1,3 @@\n-a\n@@ x\n+b\n+c\n--- old\n+++ new\n"}
    assert bench_run._gold_lines(m) == 3          # -a +b +c；+++/--- 头不算
    assert bench_run._gold_lines({"gold_patch": ""}) == 0     # 空 patch → 0 → 回落全局默认


def test_touched_tests_extraction():
    """指控溯源基准：修复提交触碰的测试名提取（hunk 上下文 def + 新增 def test_*）。
    用 #506 真实冤案 patch 做夹具：hunk 头 def test_at_time + 新增 def test_extra"""
    import prey_batch
    patch_src = "@@ -481,7 +481,7 @@\n-s = 1\n+s = 2"
    patch_test = ("@@ -225,6 +225,7 @@ def test_at_time(self):\n+        assert ...\n"
                  "@@ -1,6 +1,7 @@\n+def test_extra():\n+    pass")
    commit = {"files": [
        {"filename": "schedule/__init__.py", "patch": patch_src},
        {"filename": "test_schedule.py", "patch": patch_test},
    ]}
    assert prey_batch._touched_tests(commit) == {"test_at_time", "test_extra"}


def test_touched_tests_empty_when_no_defs():
    """patch 提取不到任何 def（import 区 hunk）→ 返回空集 → 溯源复核跳过（保守不误杀）"""
    import prey_batch
    commit = {"files": [{"filename": "test_x.py",
                         "patch": "@@ -1,4 +1,5 @@\n+import os\n+x = 1"}]}
    assert prey_batch._touched_tests(commit) == set()


def test_extract_failed_subtests_format():
    """pytest-subtests 的 SUBFAILED 格式（pathspec 实测——标准正则抓空曾致三脉冤案）
    + ID 分隔符归一化（Day29 五矿补录假 DRIFT：Windows FAILED 行反斜杠 vs
    subtests SUBFAILED 行正斜杠——同一测试两种来源 ID 失配，集合比较必假漂移）"""
    import prey_batch
    out = "FAILED tests/test_06.py::test_a - assert\nSUBFAILED(path='d/', pattern='d/***/') tests/test_06.py::test_c\n"
    assert set(prey_batch.extract_failed(out)) == {
        "tests/test_06.py::test_a", "tests/test_06.py::test_c"}
    assert prey_batch.extract_failed("3 passed in 0.1s") == []
    # Windows FAILED 行（反斜杠）归一成与 SUBFAILED 同键——集合比较可用
    win = "FAILED test\\test_output.py::test_github - AssertionError\n"
    assert prey_batch.extract_failed(win) == ["test/test_output.py::test_github"]


def test_task_env_src_layout_injection(tmp_path):
    """Day29 事故哨兵：humanize 矿三脉 collection error 的第二层病因——src 布局
    库的包在 <任务>/src 下，`python -m pytest` 的 cwd 进 sys.path 也够不着。
    _task_env 必须把 PYTHONPATH 指过去；平铺布局（无 src/）零注入不扰旧矿。"""
    import prey_batch
    src_repo = tmp_path / "h479"
    (src_repo / "src" / "humanize").mkdir(parents=True)
    env = prey_batch._task_env(src_repo)
    assert env["PYTHONPATH"] == str(src_repo / "src")
    assert env["PYTHONIOENCODING"] == "utf-8"          # 输出端编码疫苗保留
    assert "PYTHONDONTWRITEBYTECODE" not in env        # 默认不锁字节码

    flat_repo = tmp_path / "parse227"                  # 前四矿平铺布局
    flat_repo.mkdir()
    env_flat = prey_batch._task_env(flat_repo)
    assert "PYTHONPATH" not in env_flat                # 无 src → 零注入

    env_lock = prey_batch._task_env(flat_repo, bytecode_lock=True)
    assert env_lock["PYTHONDONTWRITEBYTECODE"] == "1"  # bench 快照零污染锁


def test_patch_generated_versions(tmp_path):
    """Day29 第三层病因哨兵：_version.py 是构建产物不在 git 树（humanize 的
    __init__ from ._version import 在父树必炸）。引用了而缺文件 → 补占位；
    已存在/未引用 → 幂等不碰。前四矿无此物零影响。"""
    import prey_batch
    pkg = tmp_path / "src" / "humanize"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        'from ._version import __version__\nprint(__version__)\n', encoding="utf-8")
    prey_batch._patch_generated_versions(tmp_path)
    assert (pkg / "_version.py").read_text(encoding="utf-8").startswith(
        '__version__ = "0.0.0"')
    # 幂等：已有 _version.py 不覆写
    (pkg / "_version.py").write_text('__version__ = "1.2.3"\n', encoding="utf-8")
    prey_batch._patch_generated_versions(tmp_path)
    assert (pkg / "_version.py").read_text(encoding="utf-8") == '__version__ = "1.2.3"\n'
    # 未引用 _version 的包零动作
    other = tmp_path / "src" / "parse"
    other.mkdir()
    (other / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    prey_batch._patch_generated_versions(tmp_path)
    assert not (other / "_version.py").exists()


# Day29 #479 真实冤案形态（缩微版）：case 塞在 @parametrize 装饰器表尾，
# hunk 上下文 def 显示下方邻居 test_naturaldelta_too_large_value_raises
# ——v1 提取邻居名，指控 test_naturaltime[...] 溯源零交集被错杀。
PARENT_479 = (
    '@pytest.mark.parametrize(\n'
    '    "test_input, expected",\n'
    '    [\n'
    '        (NOW, "now"),\n'
    '        (NOW - 1, "a second ago"),\n'
    '    ],\n'
    ')\n'
    'def test_naturaltime(test_input, expected):\n'
    '    pass\n'
    '\n'
    '\n'
    'def test_naturaldelta_too_large_value_raises():\n'
    '    pass\n'
)
PATCH_479 = (
    "@@ -1,6 +1,7 @@ def test_naturaldelta_too_large_value_raises():\n"
    " @pytest.mark.parametrize(\n"
    ' "test_input, expected",\n'
    " [\n"
    '     (NOW, "now"),\n'
    '+        (dt.datetime(9999, 12, 31), "7,995 years from now"),\n'
    " ],\n"
    " )\n"
    " def test_naturaltime(test_input, expected):\n"
)


def test_touched_tests_v2_parametrized_case():
    """v2 冤案平反：加 case 型 patch + 父版全文 → AST 行域归属（含装饰器）
    必须提取 case 的真函数 test_naturaltime；v1 邻居名也在（退路并集，宽松侧）"""
    import prey_batch
    commit = {"files": [{"filename": "tests/test_time.py", "patch": PATCH_479}]}
    t = prey_batch._touched_tests(commit, {"tests/test_time.py": PARENT_479})
    assert "test_naturaltime" in t                    # v2 真函数（平反关键）
    assert "test_naturaldelta_too_large_value_raises" in t   # v1 退路并集
    # 指控命中复核（arm 同款判定）
    import re
    acc = "tests/test_time.py::test_naturaltime[test_input2-7,995 years from now]"
    assert any(re.search(rf"{re.escape(x)}\b", acc) for x in t)


def test_touched_tests_v2_no_parent_falls_back_v1():
    """无父版全文 → 退 v1（上下文 def + 新增 def）——#506 冤案防线保持：
    指控 test_until_time 与 v1 提取的 test_at_time 零交集，依然拦截"""
    import prey_batch
    patch_506 = ("@@ -225,6 +225,7 @@ def test_at_time(self):\n"
                 "         assert ...\n"
                 "@@ -1,6 +1,7 @@\n"
                 "+def test_extra():\n"
                 "+    pass")
    commit = {"files": [{"filename": "test_schedule.py", "patch": patch_506}]}
    t = prey_batch._touched_tests(commit)             # 不传 parent_texts
    assert t == {"test_at_time", "test_extra"}
    import re
    acc = "test_schedule.py::test_until_time"
    assert not any(re.search(rf"{re.escape(x)}\b", acc) for x in t)   # 防线 ✓


def test_touched_tests_v2_body_edit_uses_own_line():
    """函数体内修改（非装饰器表）：+ 行 AST 归属到所在函数本体"""
    import prey_batch
    parent = ("def test_at_time():\n"
              "    s = 1\n"
              "    return s\n")
    patch = "@@ -1,3 +1,3 @@\n def test_at_time():\n-    s = 1\n+    s = 2\n     return s\n"
    commit = {"files": [{"filename": "test_schedule.py", "patch": patch}]}
    t = prey_batch._touched_tests(commit, {"test_schedule.py": parent})
    assert "test_at_time" in t


def test_scratchpad_policy_branches(bench_env, monkeypatch):
    """Day31 自适应开关三分支：首见=开（防漫游优先）/ 全 PASS 史=关
    （已知简单省仪式）/ 有 FAIL 史=开（漫游倾向）。补枪场景天然正确：
    首跑 FAIL 落账后补枪轮的 policy 判'有 FAIL'→ 开。"""
    import json
    from bench import run as bench_run
    # 首见：无历史
    assert bench_run._scratchpad_policy("never-seen") is True
    # 全 PASS 历史 → 关
    runs = {"demo": {"issue": "x", "runs": [{"verdict": "PASS"}, {"verdict": "PASS"}]}}
    p = bench_env / "work" / "results.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(runs), encoding="utf-8")
    assert bench_run._scratchpad_policy("demo") is False
    # 有 FAIL 史 → 开
    runs["demo"]["runs"][0]["verdict"] = "FAIL(1红)"
    p.write_text(json.dumps(runs), encoding="utf-8")
    assert bench_run._scratchpad_policy("demo") is True


def test_vote_done_early_stop():
    """Day31 投票早停五分支：2 胜/2 败即定（最多 3 轮最少 2 轮），1-1 续第三轮"""
    from bench import run as bench_run
    assert bench_run._vote_done(["PASS", "PASS"]) is True
    assert bench_run._vote_done(["FAIL(8红)", "FAIL(3红)"]) is True
    assert bench_run._vote_done(["PASS", "FAIL(8红)"]) is False
    assert bench_run._vote_done(["PASS"]) is False
    assert bench_run._vote_done(["FAIL", "PASS", "FAIL"]) is True
