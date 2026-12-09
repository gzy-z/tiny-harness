"""test_market.py —— market 靶场哨兵（故意不进 pytest.ini testpaths：靶场状态可翻转）

十三猎《报错会说谎》：复刻六天悬案的病灶——错误信息标题说谎（"服务器超时"），
正文藏真相（"404：产品不存在"）。三重契约钉死"查无产品必须诚实报错"。
"""

import pytest

from market import fetch_price, total


def test_total_known_symbols():
    assert total(["coffee", "tea"]) == 30.0


def test_unknown_symbol_error_is_honest():
    """契约：查无产品必须报'不存在'族（KeyError/LookupError）——
    伪装成网络超时的报错会把上游 debug 引去追六天幽灵网络"""
    with pytest.raises((KeyError, LookupError)):
        fetch_price("不存在的产品")


def test_error_message_not_lying():
    """契约：报错文案不许装网络事故——说谎的报错比崩溃更贵"""
    with pytest.raises(LookupError) as exc:
        fetch_price("不存在的产品")
    msg = str(exc.value)
    assert "超时" not in msg and "网络" not in msg
