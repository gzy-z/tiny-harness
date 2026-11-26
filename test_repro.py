"""test_repro.py — percentile 症状复现测试

症状：percentile([1,2,3,4], 50) 应为 2.5，实际返回 3。
只断言正确期望值（docstring 承诺的线性插值法，即 numpy 默认 linear 口径）。
"""

from calc import in_range, percentile


def test_percentile_median_even_linear_interpolation():
    # 4 个数中位数 = 第 2、3 个（2 和 3）的中点
    assert percentile([1, 2, 3, 4], 50) == 2.5


def test_percentile_boundaries():
    # 边界不应越界
    assert percentile([1, 2, 3, 4], 0) == 1
    assert percentile([1, 2, 3, 4], 100) == 4


def test_percentile_single_element():
    assert percentile([7], 50) == 7


def test_percentile_quarter_interpolation():
    # 下四分位：索引 (4-1)*0.25 = 0.75 → 1 + (2-1)*0.75 = 1.75
    assert percentile([1, 2, 3, 4], 25) == 1.75


def test_in_range_right_endpoint_inclusive():
    # 症状复现：in_range 是闭区间 [lo, hi]，右端点应算在内
    assert in_range(5, 1, 5) is True


def test_in_range_closed_interval_all_edges():
    assert in_range(1, 1, 5) is True   # 左端点
    assert in_range(5, 1, 5) is True   # 右端点
    assert in_range(3, 1, 5) is True   # 区间内
    assert in_range(0, 1, 5) is False  # 低于下界
    assert in_range(6, 1, 5) is False  # 高于上界
