"""runner.py —— 组装跑批：读配置、算账、出小票。"""

from shop.config import load_config
from shop.transform import total


def receipt(order, cfg=None):
    """单张订单小票，形如 'CNY 18.0'。"""
    if cfg is None:               # 只认 None 为"未提供"——{} 是合法的显式空配置，
        cfg = load_config()       # 被 cfg or ... 的真值判断吞掉是 Day21 审计抓的雷
    return f"{cfg['currency']} {total(order, cfg)}"


def run(orders):
    """跑一批订单，返回小票列表。"""
    cfg = load_config()
    return [receipt(o, cfg) for o in orders]
