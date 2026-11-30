def test_str_replace_success(tmp_path):
    from tools import str_replace
    f = tmp_path / "t.txt"
    f.write_text("第一行\n第二行\n第三行", encoding="utf-8")
    out = str_replace(str(f), "第二行", "SECOND")
    assert "手术成功" in out
    assert "SECOND" in f.read_text(encoding="utf-8")
    assert "第二行" not in f.read_text(encoding="utf-8")

def test_str_replace_not_found(tmp_path):
    from tools import str_replace
    f = tmp_path / "t.txt"
    f.write_text("hello", encoding="utf-8")
    out = str_replace(str(f), "不存在的文本", "x")
    assert "未找到" in out                    # 拒绝 + 指引
    assert f.read_text(encoding="utf-8") == "hello"   # 文件毫发无损
def test_str_replace_ambiguous(tmp_path):
    from tools import str_replace
    f = tmp_path / "t.txt"
    f.write_text("aa\naa\n", encoding="utf-8")
    out = str_replace(str(f), "aa", "SECOND")

    assert "2 次" in out                                   # 拒绝原因里报了次数
    assert f.read_text(encoding="utf-8") == "aa\naa\n"     # 文件毫发无损



def test_str_replace_fail_keeps_original():
    # 集成测试：非唯一匹配必须拒绝，且原文件一字不动（失败不回滚=事故）
    from pathlib import Path
    from tools import str_replace
    p = Path("tmp_it.py")
    p.write_text("a\na\n", encoding="utf-8")
    try:
        result = str_replace("tmp_it.py", "a", "b")      # 两处 a：非唯一
        assert "唯一" in str(result)                     # 拒绝并说明
        assert p.read_text(encoding="utf-8") == "a\na\n" # 原文未被动过
    finally:
        p.unlink()

def test_grep_finds_target():
    from tools import grep
    out = grep("load_config", "shop")
    assert "shop/config.py:" in out          # 定义处
    assert "shop/runner.py:" in out          # 引用处也搜得到


def test_grep_no_hit_and_skip_dirs():
    from tools import grep
    # 令牌拆开拼：搜全仓库找"不存在的词"会命中测试自己的字面量（自指陷阱）
    token = "zzz_" + "no_such" + "_token"
    out = grep(token)
    assert "无命中" in out
    assert "fossils" not in out and ".venv" not in out   # 跳过目录没被扫


def test_grep_ignore_case_and_suffix(tmp_path):
    from tools import grep
    (tmp_path / "x.json").write_text('{"DISCOUNT": "0.9"}', encoding="utf-8")
    out = grep("discount", str(tmp_path), suffix="*.json", ignore_case=True)
    assert "x.json:" in out and "DISCOUNT" in out      # 大小写+配置文件盲区双补
