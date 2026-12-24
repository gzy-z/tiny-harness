# 病例 BC12242310：AssertionError

## 处方（复诊只读这段）
（未结案：圈数耗尽，处方未经测试验证，待人工提炼）

## 症状（报错栈末段）
```
FAILED tests/test_api.py::test_create_string[kwargs18-My\rString-"""My\\rString"""]
FAILED tests/test_api.py::test_create_string_with_invalid_characters[kwargs8-My\rString]
FAILED tests/test_api.py::test_create_string_with_invalid_characters[kwargs9-My\r\nMy\rString]
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
tomlkit/_utils.py、tomlkit/items.py

## 根因与修法（完整复盘，供人深读）
(圈数耗尽。阶段性发现：
现在开始做最小修改。第一处：为 `from_raw` 增加针对孤立 `\r` 的校验。
全量运行的失败是环境问题：`tests/toml-test` 子模块未检出，导致 `FileNotFoundError` 在收集阶段就中断，与本次修改无关。于是我改为运行其余全部测试文件来验证回归：
建议：基于以上直接总结，勿从零重做)
