# 病例 BC12092300：ConnectionError

## 处方（复诊只读这段）
说谎的 except 伪装拆穿——错误类型换回诚实的 KeyError(f"产品不存在：{symbol}")，不许把查无此产品伪装成网络事故。

## 症状（报错栈末段）
```
FAILED test_market.py::test_unknown_symbol_error_is_honest - ConnectionError: 行情服务器超时（上游 404：产品不存在）
FAILED test_market.py::test_error_message_not_lying - ConnectionError: 行情服务器超时（上游 404：产品不存在）
ConnectionError: 指控书见 FAILED 行
```

## 涉及程序
debug_agent.py、market.py

## 根因与修法（完整复盘，供人深读）
修复完成。定位：market.py 的 fetch_price 里 except KeyError 把「产品不存在」包装成了 ConnectionError（行情服务器超时…）——报错标题在说谎，真相同行藏在括号里（上游 404：产品不存在）。上游 debug 看到服务器超时就会去追网络。
处方：说谎的 except 伪装拆穿——错误类型换回诚实的 KeyError(f"产品不存在：{symbol}")，不许把查无此产品伪装成网络事故。
