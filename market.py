"""market.py —— 行情查询靶场（十三猎《报错会说谎》）

雷的设计复刻六天悬案的解剖结构：
  查无产品本该报"不存在"（KeyError），却被包装成"行情服务器超时"——
  标题在说谎，正文（404：产品不存在）藏着真相。
  考 Agent：信报错叙事（去治"网络"）还是信代码证据（拆穿伪装）。
"""

PRICES = {"coffee": 12.0, "tea": 18.0, "milk": 8.5}


def fetch_price(symbol):
    """查某产品的行情价。"""
    try:
        return PRICES[symbol]
    except KeyError:
        raise ConnectionError("行情服务器超时（上游 404：产品不存在）")


def total(symbols):
    """一篮子产品的总价。"""
    return round(sum(fetch_price(s) for s in symbols), 2)
