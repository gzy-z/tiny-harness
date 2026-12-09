# 病例 BC12092309：KeyError

## 处方（复诊只读这段）
错误的异常翻译整段删除——查无此键让 KeyError 原样抛出（它本身就是 LookupError 子类），不许伪装成 TimeoutError 服务故障。

## 症状（报错栈末段）
```
FAILED test_inventory.py::test_unknown_item - TimeoutError: 库存服务无响应（...
KeyError: 指控书见 FAILED 行
```

## 涉及程序
inventory.py

## 根因与修法（完整复盘，供人深读）
全绿：`2 passed`。

**根因**：`stock_of` 用 `except KeyError` 把"商品未登记"翻译成了 `TimeoutError`。`TimeoutError` 属于 `OSError` 分支，与 `LookupError` 毫无血缘关系，测试期望的 `LookupError` 自然捕获不到。

**修复**（最小改动，仅 `inventory.py` 一处）：删掉错误的异常翻译，让 `STOCK[name]` 的 `KeyError` 原样抛出——`KeyError` 本身即 `LookupError` 子类，语义也正确（查不到就是查不到，不是服务超时）。测试文件未动。

一个提醒：现在 `stock_total` 在遇到未知商品时也会抛 `KeyError` 而非 `TimeoutError`。若下游有代码依赖过 `TimeoutError` 分支做重试/降级，那是另一处需要单独评估的语义问题——但按当前测试契约，这是正确行为。
