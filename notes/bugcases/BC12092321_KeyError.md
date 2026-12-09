# 病例 BC12092321：KeyError

## 处方（复诊只读这段）
`query_stock` 捕获 `KeyError` 后误抛 `TimeoutError`（跨异常族系、谎报故障语义），应改抛 `KeyError` 使其落在测试要求的 `LookupError` 族系内

## 症状（报错栈末段）
```
FAILED test_warehouse.py::test_unknown_item - TimeoutError: 库存服务无响应（...
KeyError: 指控书见 FAILED 行
```

## 涉及程序
warehouse.py

## 根因与修法（完整复盘，供人深读）
全绿：3 passed。

## 病历小结

**症状**：`test_unknown_item` 期望 `LookupError`，实际抛 `TimeoutError`。

**根因**：`warehouse.py:279` 的 `query_stock` 捕获了 `KeyError`（商品条码未登记），却包装成 `TimeoutError` 抛出。这是**语义错位**——「查不到这个商品」和「库存服务无响应」是两类完全不同的故障：

- `KeyError` ⊂ `LookupError`：找不到东西 ✅
- `TimeoutError` ⊂ `OSError`：连不上服务 ❌

调用方拿到 `TimeoutError` 会去重试、熔断、告警，而正确反应应是「这个条码不存在，报给用户」。错误类型本身就是 API 契约的一部分，谎报故障类型会把下游的异常处理全带偏。

**修法**：保留 `except KeyError` 捕获，改为抛 `KeyError` 并附中文说明，让异常落在 `LookupError` 族系内，符合测试契约。

**顺带提醒**（未改，超出最小修改范围）：`warehouse.py:277` 附近 `fetch()` 恒返回 `None`、`health_check()` 恒 `True`，都是占位实现。将来接线时注意别再把「远端拉取失败」也吞成 `KeyError`——那会变成反方向的同类 bug。

处方：`query_stock` 捕获 `KeyError` 后误抛 `TimeoutError`（跨异常族系、谎报故障语义），应改抛 `KeyError` 使其落在测试要求的 `LookupError` 族系内
