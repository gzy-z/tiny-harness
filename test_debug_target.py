"""test_debug_target.py — 靶场测试：1 绿 1 红（红的那个就是调试 Agent 的猎物）

注意：故意不进 pytest.ini 的 testpaths——靶场测试是调试 Agent 的弹药，
不是产品哨兵（21 绿不容污染）。
"""

from debug_target import is_palindrome ,max_value,top_k


def test_plain_palindrome():
    # 普通回文（绿——证明函数不是全坏）
    assert is_palindrome("abcba") is True


def test_palindrome_ignore_case():
    # docstring 承诺"忽略大小写"（红——bug 现场）
    assert is_palindrome("Aa") is True

def test_max_value_negative():
    assert max_value([-5, -2, -9]) == -2

def test_top_k():
    assert top_k([5, 1, 9, 3], 2) == [9, 5]