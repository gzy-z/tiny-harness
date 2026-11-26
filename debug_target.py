"""debug_target.py — 调试 Agent 靶场（故意带 bug，供 debug_agent 修）"""


def is_palindrome(text):
    """判断文本是否回文（忽略空格和大小写）

    Args:
        text: 待判断的文本
    """
    s = text.replace(" ", "").lower()
    return s == s[::-1]   # ← bug：docstring 承诺忽略大小写，实现却没做
def max_value(nums):
    """返回列表中的最大值

    Args:
        nums: 非空数字列表
    """
    best = 0
    for n in nums:
        if n > best:
            best = n
    return best