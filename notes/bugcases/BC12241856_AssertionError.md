# 病例 BC12241856：AssertionError

## 处方（复诊只读这段）
get_real_name 需锚定点分名中的最后一个点号（循环推进 dot_idx 到末个 `.`），而非第一个点号。

## 症状（报错栈末段）
```
FAILED tests/test_parse.py::test_get_real_name_multi_part_dotted - AssertionE...
AssertionError: 指控书见 FAILED 行
```

## 涉及程序
sqlparse/sql.py

## 根因与修法（完整复盘，供人深读）
全部通过（490 passed, 2 xfailed, 1 xpassed）；这次只改动了一处源文件。

- 故障点：`sqlparse/sql.py` 中的 `NameAliasMixin.get_real_name()`
- 根因：它用 `token_next_by(m=(T.Punctuation, '.'))` 只定位**第一个**点号；随后 `_get_first_name()` 从该点号之后向前扫描，遇到第一个 name token 就返回。因此，`db.schema.tbl.col` 返回的是中间段 `schema`。`get_parent_name()` 仍应锚定第一个点号（测试断言 `'db'`），所以未改动。
- 修法：从第一个点号开始循环向后查找点号，逐个推进到**最后一个**点号，再交给 `_get_first_name(dot_idx, real_name=True)`。这样，对于 `a.b`、`mydb.sch.func(1)`、`x.y.z AS w` 等既有断言，结果保持不变。
