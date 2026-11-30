"""test_shop.py —— shop 靶场症状测试（故意不进 pytest.ini testpaths：雷活着时这里红，杀完绿）。

契约已迁往 test_shop_contract.py（进 testpaths 的终身守卫——痊愈契约不许跟着靶场翻转）。
这里只放症状，"先考定位再给答案"的靶场纪律不变。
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


def test_receipt_with_partial_overrides():
    cfg = load_config({"discount": 0.8})
    assert receipt({"price": 10.0, "quantity": 2}, cfg) == "CNY 16.0"


def test_total_weighted():
    """运费加权：总价含 重量 × weight_rate（3 号雷症状现场）"""
    cfg = load_config()
    assert total({"price": 100.0, "quantity": 1, "weight": 2}, cfg) == 91.0
