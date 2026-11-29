"""transform.py —— 订单计算。"""


def total(order, cfg):
    """订单总价 = 单价 × 数量 × 折扣。"""
    return round(order["price"] * order["quantity"] * cfg["discount"], 2)
