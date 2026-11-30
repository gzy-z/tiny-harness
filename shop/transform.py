"""transform.py —— 订单计算。"""


def total(order, cfg):
    """订单总价 = 单价 × 数量 × 折扣 + 重量 × 计费费率。"""
    return round(order["price"] * order["quantity"] * cfg["discount"]
                 + order.get("weight", 0) * cfg["weight_rate"], 2)
