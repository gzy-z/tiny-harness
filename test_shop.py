"""test_shop.py —— shop 靶场集成哨兵（故意不进 pytest.ini testpaths：靶场测试按需手跑）。

雷的设计：病根（config 的类型转换）与症状（transform 的乘法 TypeError）分居两个文件，
考的是跨文件定位。test_config_contract 是"病根测试"——把修复钉死在正确的文件上。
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
