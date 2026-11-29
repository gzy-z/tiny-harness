"""test_shop.py —— shop 靶场集成哨兵（故意不进 pytest.ini testpaths：靶场测试按需手跑）。

雷的设计哲学：病根与症状分居不同文件，考跨文件定位；契约测试殿后——
把修复钉死在病根文件，防症状侧糊弄。
"""

from shop.config import load_config
from shop.runner import receipt
from shop.transform import total


def test_total_applies_discount():
    cfg = load_config()
    assert total({"price": 100.0, "quantity": 3}, cfg) == 270.0


def test_receipt_format():
    cfg = load_config()
    assert receipt({"price": 10.0, "quantity": 2}, cfg) == "CNY 18.0"


def test_config_contract():
    """契约：配置字段必须是可直接运算的类型（病根测试，排序故意放最后——先考定位再给答案）"""
    cfg = load_config()
    assert isinstance(cfg["discount"], float), \
        f"discount 应为 float，实际 {type(cfg['discount']).__name__}"
    assert isinstance(cfg["tax_rate"], float)


def test_receipt_with_partial_overrides():
    cfg = load_config({"discount": 0.8})
    assert receipt({"price": 10.0, "quantity": 2}, cfg) == "CNY 16.0"


def test_overrides_merge_contract():
    """合并契约：覆盖项生效，未覆盖项保留默认——部分配置不许吞掉全表"""
    cfg = load_config({"discount": 0.8})
    assert cfg["discount"] == 0.8
    assert cfg["currency"] == "CNY"
    assert cfg["tax_rate"] == 0.07
