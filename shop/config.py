"""config.py —— 店铺配置：默认值 + 外部 JSON 合并。"""

import json

DEFAULTS = {"discount": 0.9, "tax_rate": 0.07, "weight_rate": 0.5, "currency": "CNY"}


def load_config(overrides=None):
    """读取配置。契约：返回的字段必须是可直接参与运算的类型（浮点数算折扣、税率）。

    Args:
        overrides: 运行时覆盖项字典（可选）
    """
    raw = ('{"discount": "0.9", "tax_rate": "0.07", "weight_rate": "0.5",'
           ' "currency": "CNY"}')   # 模拟外部 JSON
    cfg = dict(DEFAULTS)
    cfg.update(json.loads(raw))
    if overrides:
        cfg.update(overrides)      # 覆盖项生效，未覆盖项保留默认（合并，非替换）
    # 契约：数值字段从外部 JSON 读回来是字符串，必须在此转成 float，下游才能直接运算
    for key, val in DEFAULTS.items():
        if isinstance(val, float):
            cfg[key] = float(cfg[key])
    return cfg
