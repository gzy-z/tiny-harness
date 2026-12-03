"""test_vaccine_selfcheck.py —— 疫苗自检探针（用调试 Agent 的规矩审刚装的疫苗）。

攻击者视角五路：卡死（路径别名误拦）/ 说谎的门（同名不同目录必须拦）/
教学闭环终止性 / 门拒绝不泄内容 / 部分读越权边界。
故意不进 pytest.ini testpaths：跑完绿了再晋升。
"""

import os

os.environ.setdefault("LLM_API_KEY", "test-dummy")
os.environ.setdefault("LLM_BASE_URL", "http://localhost:9")
os.environ.setdefault("LLM_MODEL", "test-model")

from tools import _READ_LOG, read_file, str_replace, write_file  # noqa: E402


def _fresh(tmp_path, name="t.txt", content="alpha\nbeta\n"):
    _READ_LOG.clear()
    f = tmp_path / name
    f.write_text(content, encoding="utf-8")
    return f


def test_gate_path_aliases_all_pass(tmp_path, monkeypatch):
    """卡死探针：相对/绝对/大写/正斜杠四种写法读过一次，全都要放行"""
    monkeypatch.chdir(tmp_path)
    _fresh(tmp_path)
    read_file("t.txt")                                   # 相对路径读
    abs_form = str(tmp_path / "t.txt")
    assert "手术成功" in str_replace(abs_form, "alpha", "ALPHA")        # 绝对路径改
    fwd = abs_form.replace("\\", "/")
    assert "手术成功" in str_replace(fwd, "ALPHA", "alpha")             # 正斜杠改
    read_file("T.TXT")                                   # 大写读
    assert "手术成功" in str_replace(abs_form, "alpha", "ALPHA")        # 原名改


def test_gate_same_name_different_dir_is_blocked(tmp_path):
    """说谎的门探针：dirA 读过不等于 dirB 读过——门说'未读'时必须真没读"""
    a = tmp_path / "a"; b = tmp_path / "b"
    a.mkdir(); b.mkdir()
    fa, fb = a / "t.txt", b / "t.txt"
    fa.write_text("x\n", encoding="utf-8")
    fb.write_text("y\n", encoding="utf-8")
    _READ_LOG.clear()
    read_file(str(fa))
    out = str_replace(str(fb), "y", "z")                 # 只读过 a/t.txt
    assert "编辑准入" in out                              # b/t.txt 必须被拦
    assert fb.read_text(encoding="utf-8") == "y\n"       # 文件毫发无损


def test_gate_teaching_loop_terminates(tmp_path):
    """闭环终止性：被拦 → 照提示去读 → 重试必须放行（否则死循环）"""
    f = _fresh(tmp_path)
    out1 = str_replace(str(f), "alpha", "ALPHA")
    assert "编辑准入" in out1 and "read_file" in out1     # 拦 + 指路
    read_file(str(f))                                     # 照做
    out2 = str_replace(str(f), "alpha", "ALPHA")
    assert "手术成功" in out2                             # 放行——教学闭环终止


def test_gate_rejection_leaks_no_file_content(tmp_path):
    """门拒绝不泄内容：现场附送只在'匹配失败'路径（那时已读过），门拒绝路径
    若也附内容 = 教 Agent 跳过 read"""
    f = _fresh(tmp_path, content="SECRET_MARKER_7788\n")
    out = str_replace(str(f), "anything", "x")
    assert "编辑准入" in out
    assert "SECRET_MARKER_7788" not in out               # 门拒绝不附带文件内容
    assert "当前文件内容" not in out


def test_partial_read_grants_full_edit_rights(tmp_path):
    """边界记录（已知洞，钉住现状）：limit=1 只读 1 行，整文件编辑权到手——
    第二道防线是唯一匹配防呆（改没看过的行会 old 对不上）"""
    f = _fresh(tmp_path, content="line1\nline2\nline3\n")
    read_file(str(f), offset=1, limit=1)                 # 只看了第 1 行
    assert "手术成功" in str_replace(str(f), "line3", "LINE3")  # 却能改第 3 行


def test_unreadable_file_double_gate(tmp_path):
    """双门探针：非法 UTF-8 的文件读不了也进不了 log——str_replace 必须被
    '编辑准入'先拦（而不是更深的读取错误），拒绝信息仍给出路"""
    f = _fresh(tmp_path, content="ok\n")
    f.write_bytes(b"ok\xff\xfe\xac\n")                   # 非法 UTF-8 字节
    _READ_LOG.clear()
    out = str_replace(str(f), "ok", "x")
    assert "编辑准入" in out                              # 门先说话，且指路 read_file


def test_write_gate_on_existing_directory(tmp_path):
    """目录陷阱：对已存在目录 write_file——门给出准入拒绝而非崩溃"""
    d = tmp_path / "adir"
    d.mkdir()
    _READ_LOG.clear()
    out = write_file(str(d), "content")
    assert "编辑准入" in out or "失败" in out             # 不崩，有解释
