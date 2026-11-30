"""test_shop_contract.py —— shop 契约常驻哨兵（进 testpaths：痊愈契约的终身守卫）。

为什么和 test_shop.py 分家：靶场症状测试跟着雷的状态翻转（不进 testpaths），
契约是痊愈后的回归资产，必须常驻清单——谁改坏 load_config，全量哨兵当场红。

契约写成类型驱动（遍历 DEFAULTS）而不是逐字段点名：点名等于给窄边界背书
（Day21 审计教训：六杀修法硬编码两个字段，第三个数值字段进来就复发）。
"""

import pytest

from shop.config import DEFAULTS, load_config
from shop.runner import receipt


def test_numeric_defaults_are_float():
    """病类契约：所有数值型默认字段出关必须是 float——不管字段叫什么名字"""
    cfg = load_config()
    for key, val in DEFAULTS.items():
        if isinstance(val, float):
            assert isinstance(cfg[key], float), \
                f"{key} 应为 float，实际 {type(cfg[key]).__name__}"


def test_overrides_merge_contract():
    """合并契约：覆盖项生效，未覆盖项保留默认——部分配置不许吞掉全表"""
    cfg = load_config({"discount": 0.8})
    assert cfg["discount"] == 0.8
    assert cfg["currency"] == "CNY"


def test_receipt_empty_cfg_fails_loud():
    """空配置 {} 不许被 cfg or ... 的真值判断静默换成全量默认——fail-loud"""
    with pytest.raises(KeyError):
        receipt({"price": 10.0, "quantity": 2}, {})
