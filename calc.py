"""calc.py — 统计小工具集（调试 Agent 的猎物小程序）"""


def average(nums):
    """返回数字列表的平均值

    Args:
        nums: 非空数字列表
    """
    return sum(nums) / len(nums)


def in_range(n, lo, hi):
    """判断 n 是否在闭区间 [lo, hi] 内（含两端）

    例：in_range(5, 1, 5) 为 True——5 就是右端点。

    Args:
        n: 数值
        lo: 下界
        hi: 上界
    """
    return lo <= n <= hi


def percentile(nums, p):
    """返回第 p 百分位的值（线性插值法）

    例：[1, 2, 3, 4] 的 50 百分位是 2.5（2 与 3 的中点）。

    Args:
        nums: 非空数字列表
        p: 百分位（0~100）
    """
    s = sorted(nums)
    k = (len(s) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)
