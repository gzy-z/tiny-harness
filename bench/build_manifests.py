"""build_manifests.py — 静态任务集清单生成（一次性，数据集溯源用）

来源三路拼装：
  - 装弹态快照：bench/tasks/<id>/repo/（由 git archive 从装弹提交导出）
  - 指控集：parse 取 .prey_armed 装弹记录；slugify 现场跑 pytest 提取 FAILED 行
  - gold_patch：上游修复提交的源码 patch（GitHub API 抓取存档 c_*.json）

跑法：.venv\\Scripts\\python bench\\build_manifests.py
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))
from prey_batch import extract_failed  # noqa: E402      # tiny-harness
BENCH = ROOT / "bench"
PREY = Path(r"E:\桌面\AI\prey_batch")             # 矿仓（装弹记录 + API 存档）

# 任务登记：id → 元数据（repo/fix_sha/parent/issue/指控书/note/快照出处）
TASKS = {
    "slugify-196": dict(repo="un33k/python-slugify", fix_sha="bc388221e3",
                        parent_sha="fee5aa338d", issue="#196 参数校验（bool 是 int 子类静默截断）",
                        tests=["test_prey.py"], api_file="c_bc388221e3.json",
                        note="刀口与上游同构；报错信息串变量（微型读串）",
                        exported_from=r"E:\桌面\AI\prey\slugify @ eb384f8"),
    "slugify-194": dict(repo="un33k/python-slugify", fix_sha="2f23599bfb",
                        parent_sha="fee5aa338d", issue="#194 错误路径原子性（半改列表）",
                        tests=["test_add_uppercase_error.py"], api_file="c_2f23599bfb.json",
                        note="两阶段校验 vs 上游延迟落盘——同构异曲",
                        exported_from=r"E:\桌面\AI\prey\slugify194 @ 6032c0c"),
    "slugify-149": dict(repo="un33k/python-slugify", fix_sha="243354893e",
                        parent_sha="26b81c2e22", issue="#149 特殊字符大写处理",
                        tests=["test.py"], api_file="c_243354893e.json",
                        note="刀口与人类一字不差（同一行同一刀）",
                        exported_from=r"E:\桌面\AI\prey_batch\243354893e @ 0e7ec05"),
    "parse-227": dict(repo="r1chardj0n3s/parse", fix_sha="b0c9f0e2f5",
                      parent_sha="71b443f4de", issue="#227 零精度浮点解析（'1.' 被当 int）",
                      tests=["tests/test_parse.py"], api_file="c_b0c9f0e2f5.json",
                      note="刀口同构：precision==0 时正则换 \\d+（if 语句 vs 上游三元）",
                      armed_dir="b0c9f0e2f5"),
    "parse-223": dict(repo="r1chardj0n3s/parse", fix_sha="ba6803d571",
                      parent_sha="738447715c", issue="#223 时间戳微秒精度丢失",
                      tests=["tests/test_bugs.py"], api_file="c_ba6803d571.json",
                      note="刀口同构异曲：字符串补零替浮点乘法（[:6]ljust vs ljust[:6]）",
                      armed_dir="ba6803d571"),
    "parse-257": dict(repo="r1chardj0n3s/parse", fix_sha="4e2b93a87f",
                      parent_sha="529dc2e01a", issue="#257 纯时间结果丢时区偏移",
                      tests=["tests/test_parse.py"], api_file="c_4e2b93a87f.json",
                      note="刀口与人类一字不差（dt.time()→dt.timetz()）",
                      armed_dir="4e2b93a87f"),
    "parse-ampm": dict(repo="r1chardj0n3s/parse", fix_sha="bcf2f66197",
                       parent_sha="0d2d28fbcc", issue="大小写不敏感下 am/pm 与 Zulu 转换",
                       tests=["tests/test_parse.py"], api_file="c_bcf2f66197.json",
                       note="刀口同构：strip().upper() 归一化（tz and vs is not None and）",
                       armed_dir="bcf2f66197"),
    "parse-267": dict(repo="r1chardj0n3s/parse", fix_sha="0f6e9e5fd0",
                      parent_sha="74d40e31f0", issue="#267 大小写不敏感月份名归一化",
                      tests=["tests/test_bugs.py"], api_file="c_0f6e9e5fd0.json",
                      note="刀口与人类一字不差（MONTHS_MAP[m.capitalize()]，第三例）",
                       armed_dir="0f6e9e5fd0"),
    "parse-275": dict(repo="r1chardj0n3s/parse", fix_sha="bc1999b1eb",
                      parent_sha="7f07b64089", issue="#275 时区感知结果可 pickle",
                      tests=["tests/test_bugs.py"], api_file="c_bc1999b1eb.json",
                      note="刀口同构异曲：__getinitargs__ 返回(分钟,name)",
                      armed_dir="bc1999b1eb"),
    # 第六矿 humanize（Day29 五杀）：src 布局 + _version.py 占位已进装弹提交——
    # 快照复验环境与猎杀时同构（_task_env 的 PYTHONPATH 注入 verify/run 同样生效）
    "humanize-479": dict(repo="python-humanize/humanize", fix_sha="318888db38",
                         parent_sha="d16e6352c9", issue="#479 远未来日期 OverflowError",
                         tests=["tests/test_time.py"], api_file="c_318888db38.json",
                         note="刀口同构：负 delta 分支折叠单 return（-delta vs abs）",
                         armed_dir="318888db38"),
    "humanize-295": dict(repo="python-humanize/humanize", fix_sha="392aef707c",
                         parent_sha="ca892b368a", issue="#295 naturaldelta 截断不四舍五入",
                         tests=["tests/test_time.py"], api_file="c_392aef707c.json",
                         note="刀口同构：num_months≥6 进位 vs round(days/365)",
                         armed_dir="392aef707c"),
    "humanize-392": dict(repo="python-humanize/humanize", fix_sha="984526c024",
                         parent_sha="14965a7495", issue="#392 intcomma 大整数溢出",
                         tests=["tests/test_number.py"], api_file="c_984526c024.json",
                         note="刀口同构级高：isinstance(value,int) 同刀（if 包裹 vs elif）",
                         armed_dir="984526c024"),
    "humanize-354": dict(repo="python-humanize/humanize", fix_sha="08cf2c3026",
                         parent_sha="e1a5c7c9ef", issue="#354 fractional 退化为 0/1 输出",
                         tests=["tests/test_number.py"], api_file="c_08cf2c3026.json",
                         note="刀口与人类一字不差（denominator==1 两行，第四例）",
                         armed_dir="08cf2c3026"),
    "humanize-329": dict(repo="python-humanize/humanize", fix_sha="823ad6096e",
                         parent_sha="7574e0cc37", issue="#329 naturalsize 单位边界舍入进位",
                         tests=["tests/test_filesize.py"], api_file="c_823ad6096e.json",
                         note="刀口准字不差：同一进位条件同一行（差 abs() 负值边界）",
                         armed_dir="823ad6096e"),
    # 五矿欠账补静态化（Day29 下午）：tabulate 3 + pathspec 2（#194/#506 判无效不进）
    "tabulate-241": dict(repo="astanin/python-tabulate", fix_sha="e6a24aa6e0",
                         parent_sha="46c9fe38d3", issue="#241 管道符未转义（github/pipe 格式）",
                         tests=["test/test_regression.py"], api_file="c_e6a24aa6e0.json",
                         note="刀口同构：同位置同转义映射 escape_map（Agent 刀更小）",
                         armed_dir="e6a24aa6e0"),
    "tabulate-align": dict(repo="astanin/python-tabulate", fix_sha="8014ec6682",
                           parent_sha="7c70bf451b", issue="github 表格对齐错误",
                           tests=["test/test_output.py"], api_file="c_8014ec6682.json",
                           note="刀口异曲同工：加 pipe 对齐线——同达 github=pipe 语义",
                           armed_dir="8014ec6682"),
    "tabulate-408": dict(repo="astanin/python-tabulate", fix_sha="3aa568c669",
                         parent_sha="2939dc1d17", issue="#408 asciidoc 输出尾空白",
                         tests=["test/test_output.py", "test/test_regression.py"],
                         api_file="c_3aa568c669.json",
                         note="刀口同构窄版：主出口 rstrip 一刀 vs 上游 4 出口全堵",
                         armed_dir="3aa568c669"),
    "pathspec-starrun": dict(repo="cpburnz/python-pathspec", fix_sha="7ff6529d39",
                             parent_sha="3dfbd9192a", issue="terminal star run d/*** 需后代目录",
                             tests=["tests/test_06_gitignore.py"], api_file="c_7ff6529d39.json",
                             note="刀口同构：_collapse_star_runs 同函数同调用点（撞名）",
                             armed_dir="7ff6529d39"),
    "pathspec-doublestar": dict(repo="cpburnz/python-pathspec", fix_sha="a7478f499c",
                                parent_sha="3dfbd9192a", issue="trailing 双星反斜杠模式判无效",
                                tests=["tests/test_04_gitignore_spec.py"],
                                api_file="c_a7478f499c.json",
                                note="刀口同构：同一行同一条件（fail-test 引导实弹首战）",
                                armed_dir="a7478f499c"),
    # 第七矿 more-itertools（Day31 五杀：方言第四态平反矿——c629 的 9 指控
    # 是嵌套 tuple SUBFAILED，平衡括号解析器修好才提取得到）
    "moreit-c629": dict(repo="more-itertools/more-itertools", fix_sha="c629214760",
                         parent_sha="08dca284ba", issue="numeric_range 超 maxsize 相等与哈希",
                         tests=["tests/test_more.py"], api_file="c_c629214760.json",
                         note="刀口与人类一字不差（len→_len 三处——第八例，方言第四态平反脉）",
                         armed_dir="c629214760"),
    "moreit-chunked": dict(repo="more-itertools/more-itertools", fix_sha="fbd55137fe",
                            parent_sha="4aeb4338ae", issue="chunked_even chunk size 校验",
                            tests=["tests/test_more.py"], api_file="c_fbd55137fe.json",
                            note="刀口与人类一字不差（n<0 抛错三行同文案——第五例）",
                            armed_dir="fbd55137fe"),
    "moreit-replace": dict(repo="more-itertools/more-itertools", fix_sha="af341af7fd",
                            parent_sha="4aeb4338ae", issue="replace() 空迭代器泄 padding",
                            tests=["tests/test_more.py"], api_file="c_af341af7fd.json",
                            note="刀口与人类一字不差（fillvalue=_marker 同行——第六例）",
                            armed_dir="af341af7fd"),
    "moreit-allunique": dict(repo="more-itertools/more-itertools", fix_sha="71e070b35d",
                              parent_sha="81c21a8db1", issue="all_unique falsey key",
                              tests=["tests/test_more.py"], api_file="c_71e070b35d.json",
                              note="刀口与人类一字不差（key is not None 同行——第七例）",
                              armed_dir="71e070b35d"),
    "moreit-peekable": dict(repo="more-itertools/more-itertools", fix_sha="e6ce1b0f65",
                             parent_sha="b21ec4ee8e", issue="peekable 负 step 切片边界",
                             tests=["tests/test_more.py"], api_file="c_e6ce1b0f65.json",
                             note="刀口同构：负 step 省略 stop 只缓存到 start",
                             armed_dir="e6ce1b0f65"),
    # 第八矿 sqlparse（Day33 五杀：xfailed 第五方言平反矿——53ff 两轮合计）
    "sqlparse-332": dict(repo="andialbrecht/sqlparse", fix_sha="f66d12c245",
                          parent_sha="df8e28495a", issue="#332 点分名超两段 get_real_name",
                          tests=["tests/test_parse.py"], api_file="c_f66d12c245.json",
                          note="刀口同构异曲：锚最后一个点",
                          armed_dir="f66d12c245"),
    "sqlparse-ctas": dict(repo="andialbrecht/sqlparse", fix_sha="111b35cffc",
                           parent_sha="f80af6a400", issue="CREATE TABLE AS 小写 as 漏函数分组",
                           tests=["tests/test_grouping.py"], api_file="c_111b35cffc.json",
                           note="刀口与人类一字不差（.upper() == AS 同行——第九例）",
                           armed_dir="111b35cffc"),
    "sqlparse-826": dict(repo="andialbrecht/sqlparse", fix_sha="5ca50a2ee9",
                          parent_sha="acd8e5817b", issue="#826 BEGIN TRANSACTION 分割",
                          tests=["tests/test_split.py"], api_file="c_5ca50a2ee9.json",
                          note="刀口同构：BEGIN 后 transaction 词不进块",
                          armed_dir="5ca50a2ee9"),
    "sqlparse-809": dict(repo="andialbrecht/sqlparse", fix_sha="1a3bfbd50b",
                          parent_sha="e92a032c81", issue="#809 BEGIN...END 内分号误分割",
                          tests=["tests/test_split.py"], api_file="c_1a3bfbd50b.json",
                          note="刀口同构：分号块内不分割",
                          armed_dir="1a3bfbd50b"),
    "sqlparse-escape": dict(repo="andialbrecht/sqlparse", fix_sha="53ff44b53e",
                             parent_sha="e7d95d494c", issue="输出格式化器反斜杠未转义",
                             tests=["tests/test_format.py"], api_file="c_53ff44b53e.json",
                             note="刀口同构：先转义反斜杠防引号逃逸（xfailed 冤案平反脉）",
                             armed_dir="53ff44b53e"),
    # 第九矿 tomlkit（Day33 深夜：4/5 首见矿内 FAIL——#732 复杂度墙进集留投票样本）
    "tomlkit-695": dict(repo="python-poetry/tomlkit", fix_sha="dee4dccd45",
                         parent_sha="bb7cdd58ac", issue="#695 Float 无位数取整整数",
                         tests=["tests/test_items.py"], api_file="c_dee4dccd45.json",
                         note="刀口同构：round 返回整数态",
                         armed_dir="dee4dccd45"),
    "tomlkit-610": dict(repo="python-poetry/tomlkit", fix_sha="f466807e25",
                         parent_sha="0518af2539", issue="#610 整数下划线字符串保留",
                         tests=["tests/test_api.py"], api_file="c_f466807e25.json",
                         note="刀口同构：parse 保留 trivia 下划线",
                         armed_dir="f466807e25"),
    "tomlkit-539": dict(repo="python-poetry/tomlkit", fix_sha="096148f894",
                         parent_sha="5fe4329fee", issue="#539 多行串裸回车转义拒绝",
                         tests=["tests/test_api.py"], api_file="c_096148f894.json",
                         note="刀口同构：裸 CR 转义/拒绝双路",
                         armed_dir="096148f894"),
    "tomlkit-732": dict(repo="python-poetry/tomlkit", fix_sha="87fc86a8d1",
                         parent_sha="3cdcbde4f3", issue="#732 删内联表嵌套点键后无效 TOML",
                         tests=["tests/test_items.py"], api_file="c_87fc86a8d1.json",
                         note="FAIL 复杂度墙：24 行容器重构超预算（首见矿内 FAIL 诚实收案）",
                         armed_dir="87fc86a8d1"),
    "tomlkit-642": dict(repo="python-poetry/tomlkit", fix_sha="c07c0c15c4",
                         parent_sha="8c30fc17d9", issue="#642 CRLF 混合换行行列表报错",
                         tests=["tests/test_parser.py"], api_file="c_c07c0c15c4.json",
                         note="刀口同构：行列号按实际换行计算",
                         armed_dir="c07c0c15c4"),
}


def gold_patch(api_file):
    """上游修复的源码 patch（剔除测试文件——刀口对比只看源码刀）"""
    d = json.loads((PREY / api_file).read_text(encoding="utf-8"))
    parts = []
    for f in d["files"]:
        fn = f["filename"]
        if fn.endswith(".py") and "test" not in Path(fn).name.lower() \
                and "pycache" not in fn and f.get("patch"):
            parts.append(f["patch"])
    return "\n".join(parts)


def derive_accusations(repo_dir, test_file):
    """现场跑指控书提取 FAILED 行（slugify 没存装弹记录，快照现场重新验雷）"""
    from prey_batch import _task_env
    env = _task_env(repo_dir, bytecode_lock=True)     # src 布局注入（Day29 同族补漏）
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-o", "addopts=",
                        "-p", "no:cacheprovider", test_file],
                       cwd=repo_dir, text=True, capture_output=True, env=env)
    return extract_failed(r.stdout or "")


def main():
    for tid, meta in TASKS.items():
        repo_dir = BENCH / "tasks" / tid / "repo"
        if meta.get("armed_dir"):                 # parse：指控集取装弹记录
            acc = json.loads((PREY / meta["armed_dir"] / ".prey_armed")
                             .read_text(encoding="utf-8"))["accusations"]
        else:                                     # slugify：快照现场验雷
            acc = derive_accusations(repo_dir, meta["tests"][0])
        if not acc:
            print(f"⛔ {tid} 指控集为空——快照不红，数据集坏！")
            sys.exit(1)
        manifest = {
            "id": tid, "repo": meta["repo"], "fix_sha": meta["fix_sha"],
            "parent_sha": meta["parent_sha"], "issue": meta["issue"],
            "tests": meta["tests"], "accusations": acc,
            "gold_patch": gold_patch(meta["api_file"]),
            "knife_note": meta["note"],
            "exported_from": meta.get("exported_from",
                                      rf"E:\桌面\AI\prey_batch\{meta.get('armed_dir')} @ HEAD"),
            "origin": "SWE-bench 配方：父提交病体 + 修复提交指控书；静态化于 Day25（双矿），"
                      "Day29 扩第六矿 humanize（src 布局五杀）+ 补五矿 tabulate/pathspec，Day31 第七矿 more-itertools、Day33 第八矿 sqlparse、Day33 深夜第九矿 tomlkit",
        }
        (BENCH / "tasks" / tid / "task.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"✓ {tid}：指控 {len(acc)} 条 · gold {len(manifest['gold_patch'])} 字符")
    print(f"\n{len(TASKS)} 清单落地。")


if __name__ == "__main__":
    main()
