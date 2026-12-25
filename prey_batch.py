"""prey_batch.py — SWE-bench 配方自动化：挖上游 bugfix → 装弹 → 跑杀 → 记分

C 菜第三格血条：把"真实修复率"从单矿 3 样本攒到双矿 9。配方即十杀/十一杀验证过的：
  源码取父提交（带病态）+ 测试取修复提交（指控书）+ 跑 debug_agent（红→绿）+ 外壳终审。
  第二矿脉 r1chardj0n3s/parse：任务级 repo 字段（三元组），多矿共一架矿机。

设计要点：
- 每杀独立子进程（cwd=猎物目录）——疫苗准入制每杀自然重置（跨轮残留边界不存在于本路线）
- 布雷即验雷：装弹时跑测试，失败集非空才算有效任务；指控集全记录进报表
- 外壳终审：杀完由本脚本亲跑 pytest 复核，不采信 Agent 自述
- 断点续跑：state.json 记各任务阶段（fetched/armed/killed），网络窗口晃就重跑
- 预注册判定：PASS = 装弹失败集全部转绿且无新失败
- 封盘矿的战果固化进 DONE（TASKS 只放活矿——防全流程模式重复猎杀已痊愈猎物）

用法：
  .venv\\Scripts\\python prey_batch.py           # 全流程（装弹+跑杀）
  .venv\\Scripts\\python prey_batch.py --arm     # 只装弹（网络窗口开着时先跑这段）
  .venv\\Scripts\\python prey_batch.py --kill    # 只跑杀（装弹齐了之后）
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
PY = sys.executable
DEBUG_AGENT = ROOT / "debug_agent.py"

load_dotenv(ROOT / ".env")                       # GITHUB_TOKEN 从 .env 读（永不进仓库）
_GH_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

WORK = Path(r"E:\桌面\AI\prey_batch")          # 猎物仓（仓库外）
REPORT = ROOT / "notes" / "swebench_batch.md"
STATE = WORK / "state.json"
TOKEN_RE = re.compile(r"消耗 (\d+) tokens（发送 (\d+) / 生成 (\d+)")

# python-slugify 矿战果（手工两杀 + 批量一杀）——矿脉已封盘，固化入账防重复猎杀
DONE = [
    {"id": "h10-196", "issue": "#196 参数校验（bool 是 int 子类静默截断）",
     "tokens": 33860, "verdict": "PASS", "note": "刀口与上游同构；报错信息串变量（微型读串）"},
    {"id": "h11-194", "issue": "#194 错误路径原子性（半改列表）",
     "tokens": 19709, "verdict": "PASS", "note": "两阶段校验 vs 上游延迟落盘——同构异曲"},
    {"id": "batch-243354893e", "issue": "#149 特殊字符大写处理",
     "tokens": 26864, "verdict": "PASS", "note": "刀口与人类一字不差（同一行同一刀）"},
]

# 本批候选（repo, sha, 标签）——挖矿人工完成，装配/猎杀自动化。
# 第二矿脉 r1chardj0n3s/parse：零依赖纯 Python + 2023-11 起 pytest 化 + 经典线性史
# （PR merge 与修复提交分离），六条脉全部"源码+测试"双文件结构（SWE-bench 配方合格）
TASKS = [
    ("r1chardj0n3s/parse", "b0c9f0e2f5", "#227 零精度浮点解析（'1.' 被当 int）"),
    ("r1chardj0n3s/parse", "ba6803d571", "#223 时间戳微秒精度丢失"),
    ("r1chardj0n3s/parse", "4e2b93a87f", "#257 纯时间结果丢时区偏移"),
    ("r1chardj0n3s/parse", "bcf2f66197", "大小写不敏感下 am/pm 与 Zulu 转换"),
    ("r1chardj0n3s/parse", "0f6e9e5fd0", "#267 大小写不敏感月份名归一化"),
    ("r1chardj0n3s/parse", "bc1999b1eb", "#275 时区感知结果可 pickle"),
    # 第三/四矿（Day27：#5 前置 B 攒卡库）：schedule 1 脉 + tabulate 3 脉
    # schedule 矿 Windows 只可开采 2022-04 前的脉（之后 test_schedule.py 头部
    # 有 time.tzset()——Windows 无此函数，整文件 import 即炸，#569/#583 弃）
    ("dbader/schedule", "4a3b1a4916", "#506 days 正则模式错误"),
    ("astanin/python-tabulate", "e6a24aa6e0", "#241 管道符未转义（github/pipe 格式）"),
    ("astanin/python-tabulate", "8014ec6682", "github 表格对齐错误"),
    ("astanin/python-tabulate", "3aa568c669", "#408 asciidoc 输出尾空白"),
    # 第五矿 cpburnz/python-pathspec（Day28：纯算法零依赖，2026-12 活跃修复期）
    ("cpburnz/python-pathspec", "651ceb2b1c", "#194 bracket 表达式前导 : . = 转义"),
    ("cpburnz/python-pathspec", "7ff6529d39", "terminal star run d/*** 需后代目录"),
    ("cpburnz/python-pathspec", "a7478f499c", "trailing 双星反斜杠模式判无效"),
    # 第六矿 python-humanize/humanize（Day29：纯算法+活跃修复期；提交史 100 条
    # 大半是 i18n/.po 翻译提交不符合配方，淘出 5 条"源码+测试"双文件脉）。
    # 823ad6096e 上游还有一版 7574e0cc37（metric SI 前缀进位）是它的姊妹脉，
    # 已存 c_ca892b368a/c_e46732ed23 作备胎（arm 判无效时替补）。
    ("python-humanize/humanize", "318888db38", "#479 远未来日期 OverflowError"),
    ("python-humanize/humanize", "392aef707c", "#295 naturaldelta 截断不四舍五入"),
    ("python-humanize/humanize", "984526c024", "#392 intcomma 大整数溢出"),
    ("python-humanize/humanize", "08cf2c3026", "#354 fractional 退化为 0/1 输出"),
    ("python-humanize/humanize", "823ad6096e", "#329 naturalsize 单位边界舍入进位"),
    # 第七矿 more-itertools/more-itertools（Day31：纯算法零依赖+活跃修复期，
    # 平铺布局无 src 税。25 条 bugfix 候选剔 merge 后淘 5 脉：
    # 数学精度 1 + 参数校验 1 + 迭代边界 2 + falsey 边界 1）。
    # 7df0f55010（变量名冲突）无测试改动=无指控书，弃。
    ("more-itertools/more-itertools", "c629214760", "numeric_range 超 maxsize 相等与哈希"),
    ("more-itertools/more-itertools", "fbd55137fe", "chunked_even chunk size 校验"),
    ("more-itertools/more-itertools", "af341af7fd", "replace() 空迭代器泄 padding"),
    ("more-itertools/more-itertools", "71e070b35d", "all_unique falsey key"),
    ("more-itertools/more-itertools", "e6ce1b0f65", "peekable 负 step 切片边界"),
    # 第八矿 andialbrecht/sqlparse（Day32：纯 Python 零依赖+2024-26 连续修复期，
    # SQL 词法/分组/分割 bug。六脉全合格取五：e92a032c81 金刀 1 行做备胎）
    ("andialbrecht/sqlparse", "f66d12c245", "#332 点分名超两段 get_real_name"),
    ("andialbrecht/sqlparse", "111b35cffc", "CREATE TABLE AS 小写 as 漏函数分组"),
    ("andialbrecht/sqlparse", "5ca50a2ee9", "#826 BEGIN TRANSACTION 分割"),
    ("andialbrecht/sqlparse", "1a3bfbd50b", "#809 BEGIN...END 内分号误分割"),
    ("andialbrecht/sqlparse", "53ff44b53e", "输出格式化器反斜杠未转义"),
    # 第九矿 python-poetry/tomlkit（Day33：格式保留/解析类 bug 新类型，
    # 2026 全年活跃 29 条候选。仓库已从 sdispater 搬到 python-poetry 组织
    # ——重定向不跟随时 API 回 Moved Permanently。六验全合格取五：
    # 61941deb3c（__add__ 转义）备胎）
    ("python-poetry/tomlkit", "dee4dccd45", "#695 Float 无位数取整整数"),
    ("python-poetry/tomlkit", "f466807e25", "#610 整数下划线字符串保留"),
    ("python-poetry/tomlkit", "096148f894", "#539 多行串裸回车转义拒绝"),
    ("python-poetry/tomlkit", "87fc86a8d1", "#732 删内联表嵌套点键后无效 TOML"),
    ("python-poetry/tomlkit", "c07c0c15c4", "#642 CRLF 混合换行行列表报错"),
    # 卡库冲刺营（Day35：冲 50 的最后一段——已勘察三库混编 14 脉，
    # 候选池 sqlparse 19/tomlkit 23/more-it 5 里验双文件后入列；
    # d1d8060274/ef2012a5ee 无测试=无指控书弃；53185f23d7 等 4 条
    # 补勘察撞配额干涸，下窗口回填 3 条补齐 17）
    ("andialbrecht/sqlparse", "be3b7a68d0", "换行分割二次型 DoS"),
    ("andialbrecht/sqlparse", "3512a9d869", "畸形分组输入格式化崩"),
    ("andialbrecht/sqlparse", "bb3c50a52d", "PHP 输出美元符未转义 CVE"),
    ("andialbrecht/sqlparse", "20caed8316", "CLI 格式错时截断文件"),
    ("python-poetry/tomlkit", "759ca3f2ba", "#744 数字后非 TOML 空白拒绝"),
    ("python-poetry/tomlkit", "cb9cb4c4a4", "#726 dumps 写 str 子类底层字符"),
    ("python-poetry/tomlkit", "ce90030aad", "#721 bytes 严格 UTF-8 解码"),
    ("python-poetry/tomlkit", "f91f20ca95", "#694 点键后乱序表头"),
    ("python-poetry/tomlkit", "d41d237103", "#631 表数组切片赋值序列化"),
    ("python-poetry/tomlkit", "55d07680ca", "乱序表更新丢 sibling"),
    ("python-poetry/tomlkit", "29c31d2d08", "表数组间隔的乱序超表排序"),
    ("python-poetry/tomlkit", "1c551e5d2e", "Container/Table 缺 __deepcopy__"),
    ("more-itertools/more-itertools", "50c9b147c9", "random_product 负 repeat 校验"),
    ("more-itertools/more-itertools", "67fcf64047", "#1308 bucket falsey validator"),
]


def _retry(fn, tries=5, wait=2, what=""):
    for i in range(tries):
        try:
            return fn()
        except urllib.error.HTTPError as e:
            if e.code == 403:
                tip = ("已带 token 仍 403——查令牌权限/有效期" if _GH_TOKEN else
                       "未认证 60 发/小时，且共享 IP 被陌生人烧光——建 GITHUB_TOKEN 贴 .env（见 .env.example）")
                raise RuntimeError(f"GitHub API 限流（403）：{tip}——等窗口重置再跑，已抓的自动跳过") from e
            if e.code in (404, 422):
                # 资源不存在=永久失败（SHA 被上游 force-push 改写/仓库删除）——
                # 六天误诊教训：422 被当网络抖动重试，追了六天"幽灵窗口"
                raise RuntimeError(f"资源不存在（HTTP {e.code}）——上游可能改写了历史，任务作废换 SHA") from e
            body = ""
            try:
                body = e.read().decode()[:120]      # 错误体必须入日志——证据不许销毁
            except Exception:  # noqa: BLE001
                pass
            print(f"    ... {what} HTTP {e.code}: {body}")
        except Exception as e:
            print(f"    ... {what} 第{i+1}次失败: {type(e).__name__}")
            time.sleep(wait)
    raise RuntimeError(f"{what} 重试 {tries} 次全败（网络窗口可能关了）")


def api(repo, path):
    socket.setdefaulttimeout(12)
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}{path}")
    if _GH_TOKEN:                                # token=5000 发/小时且按令牌计——共享 IP 陌生人烧不到你
        req.add_header("Authorization", f"Bearer {_GH_TOKEN}")
    return _retry(lambda: json.load(urllib.request.urlopen(req)),
                  what=f"API {repo}{path}")


def raw(repo, sha, filepath):
    socket.setdefaulttimeout(12)
    url = f"https://raw.githubusercontent.com/{repo}/{sha}/{filepath}"
    return _retry(lambda: urllib.request.urlopen(url).read(), what=f"raw {filepath}")


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {}


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def _is_test(path):
    p = Path(path)
    return p.suffix == ".py" and p.name.lower().startswith("test")


def _strip_addopts(d):
    """环境修平：剥离 ini 注入的 pytest 启动参数（--cov 等插件本机没有）。
    猎场里病必须是测试失败的唯一原因——环境缺陷会引 Agent 修环境不修 bug。"""
    for cfg in ("pyproject.toml", "pytest.ini", ".pytest.ini", "setup.cfg", "tox.ini"):
        f = d / cfg
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        cleaned = "\n".join(ln for ln in text.splitlines()
                            if not re.match(r"\s*addopts\s*=", ln))
        if cleaned != text:
            f.write_text(cleaned + "\n", encoding="utf-8")
            print(f"    修平 {cfg}（剥离 addopts）")


def _task_env(d, bytecode_lock=False):
    """任务级 subprocess 环境（一处正源，矿机两处 + bench 四处全引用）。
    Day29 诊断（humanize 矿三脉 collection error 分两层）：src 布局库的包在
    <任务>/src 下，`python -m pytest` 的 cwd 进 sys.path 也够不着——PYTHONPATH
    指过去才可导入；目录不存在则 Python 静默忽略，前四矿平铺布局零影响。
    另一层是测试依赖税（freezegun）——已手动装 venv，分诊闸兜底漏装场景。"""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    src = Path(d) / "src"
    if src.is_dir():
        env["PYTHONPATH"] = str(src)
    if bytecode_lock:
        env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _patch_generated_versions(d):
    """构建生成物补全（Day29 第三层病因）：_version.py 是 setuptools-scm/hatch
    的构建产物**不在 git 树**，按树下载永远缺它——humanize 的 __init__.py
    `from ._version import __version__` 在源码树上必炸（1 error during collection）。
    引用了而文件缺失 → 写占位 0.0.0（版本值不进测试判定，前四矿无此物零影响）。
    在验雷前调用：补的文件进初始 commit，不算 Agent 刀口。幂等可重入。"""
    for init in Path(d).rglob("__init__.py"):
        pkg = init.parent
        if "__pycache__" in pkg.name or "site-packages" in str(pkg):
            continue
        try:
            text = init.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "_version" not in text or (pkg / "_version.py").exists():
            continue
        (pkg / "_version.py").write_text(
            '__version__ = "0.0.0"  # 矿机补生成（构建产物不在 git 树）\n',
            encoding="utf-8")
        print(f"    补构建生成物 {pkg.name}/_version.py（占位 0.0.0）")


def _subfailed_ids(out):
    """SUBFAILED 行的平衡括号解析（方言第四态：more-itertools 实测）——参数可为
    嵌套 tuple 字面量 `SUBFAILED(args1=(0, 10**30, 1), args2=(...)) id`，内层
    闭括号让 [^)]* 正则够不到外层闭而整行失配（9 failed 提取 0 条 → arm 误判
    "装弹态全绿"冤杀脉）。深度计数通吃简单/嵌套两态。"""
    ids = []
    for m in re.finditer(r"(?m)^SUBFAILED\(", out):
        i, depth = m.end(), 1
        while i < len(out) and depth:
            if out[i] == "(":
                depth += 1
            elif out[i] == ")":
                depth -= 1
            i += 1
        rest = out[i:].split("\n", 1)[0]            # 外层闭括号后的同行剩余
        mm = re.match(r"\s*(\S+)", rest)
        if mm:
            ids.append(mm.group(1))
    return ids


def extract_failed(out):
    """从 pytest 输出提取失败测试 id（全仓唯一正源，6 个调用点共享）。
    两种格式（pathspec 实测补的第二种——SUBFAILED 不匹配标准正则曾致三脉冤案）：
    FAILED tests/x.py::t                —— 标准 pytest
    SUBFAILED(path=...) tests/x.py::t   —— subtest 失败（简单参数 / 嵌套 tuple 皆可）
    ID 归一化（Day29 五矿补录 DRIFT 冤案）：Windows 的 FAILED 行输出反斜杠路径
    （pytest normpath），subtests 的 SUBFAILED 行输出正斜杠——同一条测试在两种
    来源下 ID 不同，集合比较必失配（数量对称的"指控转绿+新红"假 DRIFT）。
    统一替换成正斜杠（比较键，不回显路径语义）。"""
    ids = re.findall(r"FAILED (\S+)", out)
    ids += _subfailed_ids(out)
    return [i.replace("\\", "/") for i in ids]


def _owner_functions(parent_text):
    """父版测试文件的 行号→函数名 映射（AST 语法级归属，含装饰器行域）。
    加 case 型 patch 的 case 塞在 @parametrize([...]) 装饰器表达式里——
    v1 的 hunk 上下文 def 是 git heuristic 显示的邻居函数（错位），暴力
    上/下扫也会穿装饰器到邻居。只有 AST 的函数行域（装饰器起点到函数体
    终点）能把表内行号归属到正确的函数。SyntaxError 退空表走 v1。"""
    import ast
    owners = {}
    try:
        tree = ast.parse(parent_text)
    except SyntaxError:
        return owners
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = node.lineno
            if node.decorator_list:
                start = min(start, min(d.lineno for d in node.decorator_list))
            for ln in range(start, node.end_lineno + 1):
                owners[ln] = node.name
    return owners


def _touched_tests(commit, parent_texts=None):
    """修复提交触碰的测试名——指控溯源复核的基准：指控集应与它有交集，空 = 顺路红。
    v1：hunk 上下文 def + 新增 def（git heuristic 显示的 def 常是 hunk 邻居——
    Day29 #479/#295 双冤案：case 进 test_naturaltime 的装饰器表，上下文显示
    test_naturaldelta_too_large_value_raises，溯源闸错杀两脉）。
    v2：有父版全文时按 AST 行域归属（含装饰器——参数化 case 的真函数），
    并入 v1 退路（宽松并集：#506 防线靠指控名不在并集，依然拦截）。"""
    names = set()
    parent_texts = parent_texts or {}
    for f in commit["files"]:
        if not _is_test(f["filename"]):
            continue
        patch = f.get("patch") or ""
        owners = _owner_functions(parent_texts[f["filename"]]) \
            if f["filename"] in parent_texts else {}
        in_hunk, old_lineno = False, 0
        for ln in patch.splitlines():
            hm = re.match(r"@@ -(\d+)", ln)
            if hm:
                in_hunk = True
                old_lineno = int(hm.group(1)) - 1
                cm = re.search(r"def (\w+)\s*\(", ln)     # v1：上下文 def（退路）
                if cm:
                    names.add(cm.group(1))
                continue
            if not in_hunk:
                continue                                   # diff 文件头（---/+++/index）
            if ln.startswith("+"):
                dm = re.match(r"\+\s*(?:async\s+)?def (\w+)\s*\(", ln)  # v1：新增 def
                if dm:
                    names.add(dm.group(1))
                elif owners:
                    # v2：+ 行插入点 = 旧行 old_lineno 之后 → 取下一行归属
                    #（表头 case 的上一行是邻居尾行，下一行才是装饰器行）
                    name = owners.get(old_lineno + 1) or owners.get(old_lineno)
                    if name:
                        names.add(name)
            elif ln.startswith("-"):
                name = owners.get(old_lineno + 1)          # 删除行自身归属
                if name:
                    names.add(name)
                old_lineno += 1
            else:
                old_lineno += 1                            # 上下文行
    return names


SKIP_EXT = {".png", ".jpg", ".ico", ".gif", ".pdf", ".svg"}
SKIP_DIRS = {"benchmarks", "doc", "dev", ".github", "docs", ".readthedocs"}


def _keep_path(path, size):
    """树文件保留口径（一处正源，raw 逐文件与 tarball 两路共用）。
    examples 只剔根级（第九矿 tomlkit 实测误伤：tests/examples/ 是测试
    fixture 目录；根级 examples 才是文档示例死重）。"""
    p = Path(path)
    if p.suffix.lower() in SKIP_EXT:
        return False
    if set(p.parts[:-1]) & SKIP_DIRS:
        return False
    if len(p.parts) > 1 and p.parts[0] == "examples":
        return False
    return size < 200_000


def _tarball(repo, ref):
    """codeload tarball 通道（Day35）：raw 域间歇死透（连 000）时逐文件
    raw 全卡死 14 脉装弹——codeload 一次拿全树且不走 API 配额、不走 raw 域。
    本地缓存命中直接用（网络夜晚三通道全间歇的对策：预热包→arm 秒级）。
    3 次重试×5s。ref 必须 40 位全 sha（codeload 只认完整 ref，短 sha 404）。
    失败返回 None 退 raw 老路。"""
    import tarfile, time, urllib.request
    url = f"https://codeload.github.com/{repo}/tar.gz/{ref}"
    tmp = WORK / f".tar_{ref[:10]}.tgz"
    if tmp.exists():
        try:
            tarfile.open(tmp)                 # 坏包炸掉走重拉
            return tmp
        except Exception:
            tmp.unlink(missing_ok=True)
    for attempt in range(3):
        if attempt:
            time.sleep(5)
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                tmp.write_bytes(r.read())
            tarfile.open(tmp)                 # 打开验证（坏包早爆）
            return tmp
        except Exception:
            continue
    tmp.unlink(missing_ok=True)
    return None


def _extract_tree(tar_path, d, only_paths=None):
    """tarball 解包到 d（剥顶目录 repo-sha/）。only_paths 给定时只解这些
    （修复版测试覆盖用）；否则按 _keep_path 全树瘦身解包。"""
    import tarfile
    n = 0
    with tarfile.open(tar_path) as tf:
        # key 统一 as_posix（Windows 的 str(Path) 是反斜杠——与 c_json 的
        # filename 正斜杠键不匹配 → only_paths 全 miss → 误退 raw 老路）
        members = {Path(*Path(m.name).parts[1:]).as_posix(): m
                   for m in tf.getmembers() if m.isfile() and len(Path(m.name).parts) > 1}
        for rel, m in members.items():
            if only_paths is not None and rel not in only_paths:
                continue
            if only_paths is None and not _keep_path(rel, m.size):
                continue
            dst = d / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(tf.extractfile(m).read())
            n += 1
    return n


def arm(repo, sha, label):
    """装弹：父提交全树 + 修复提交的测试文件覆盖 + 布雷验雷（记录指控集）。
    完成标记 .prey_armed——目录存在不等于装完。
    通道（Day35 tarball 改造）：codeload 主路（一次全树+不走 API/raw）；
    raw 逐文件退路（内容按 sha 恒定 → 文件级断点，间歇网络多轮补）；
    commit 详情优先读本地 c_*.json 勘察存档（零 API），缺才走 API。"""
    d = WORK / sha[:10]
    if (d / ".prey_armed").exists():
        print(f"  ✓ {label} 已装弹（跳过抓取）")
        return d, json.loads((d / ".prey_armed").read_text(encoding="utf-8"))["tests"]
    # 半成品不再推倒（内容按 sha 恒定，复用安全）；验雷/溯源失败才 rmtree
    c_local = WORK / f"c_{sha[:10]}.json"
    if c_local.exists():
        commit = json.loads(c_local.read_text(encoding="utf-8"))
    else:
        commit = api(repo, f"/commits/{sha}")
    parent = commit["parents"][0]["sha"]
    print(f"  ▶ {label}：父提交 {parent[:10]}")

    tb = _tarball(repo, parent)
    if tb:
        n = _extract_tree(tb, d)
        tb.unlink(missing_ok=True)
        print(f"    树 tarball 一次解包（{n} 文件）")
    else:
        tree = api(repo, f"/git/trees/{parent}?recursive=1")
        # 全树抓取（含 README/pyproject 等非 .py）——首版只抓 .py 的代价：4 发空包弹
        # （test_readme_examples 读 README 验证行为，文件缺失=环境性红，非病因）
        py_files = [t["path"] for t in tree["tree"] if _keep_path(t["path"], t.get("size", 0))]
        for path in py_files:
            dst = d / path
            if dst.exists():
                continue                  # 文件级断点：上轮已抓（raw 内容按 sha 恒定）
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw(repo, parent, path))
            print(f"    源 {path}")
    _strip_addopts(d)

    test_paths = [f["filename"] for f in commit["files"] if _is_test(f["filename"])]
    if not test_paths:
        raise RuntimeError(f"{label}：修复提交不含测试文件——无法构成指控书")
    # ⚠️ 测试覆盖段绝不设断点：指控书 = 修复提交版覆盖父版，内容不同——
    # Day28 实弹翻车：父树先抓了父版 test_08，覆盖段被"已存在"跳过，
    # 指控书没换血，三脉全绿误判无效。覆盖语义 ≠ 下载语义，无条件覆盖。
    # 覆盖前把父版存档（.prey_parent_tests/）——溯源 v2 的行号定位基准：
    # 首跑 dst 是父树刚下的父版；断点重跑存档已在（幂等）。修复提交新建
    # 的测试文件无父版 → 不存档，溯源退 v1。
    # 修复版测试覆盖（Day35 tarball 通道：修复树一次拉包循环内复用；
    # 退路 raw 逐文件。首次实跑教训：循环内逐文件拉包 = 同树重复下载
    # ×N 还触发 codeload 频率限制——一次拉、多文件解）
    # ⚠️ ref 必须用 40 位全 sha（commit["sha"]）：TASKS 传 10 位短 sha，
    # codeload 只认完整 ref（短 sha 直接 404 退 raw——父树成功修复树
    # 失败的不对称实锤，通道方言又一例；raw 域反而认短 sha）
    tb_fix = _tarball(repo, commit["sha"])
    try:
        for path in test_paths:
            dst = d / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            arc = d / ".prey_parent_tests" / path
            if not arc.exists() and dst.exists():
                arc.parent.mkdir(parents=True, exist_ok=True)
                arc.write_bytes(dst.read_bytes())
            got = False
            if tb_fix:
                n = _extract_tree(tb_fix, d, only_paths={path})
                got = n > 0
            if not got:
                dst.write_bytes(raw(repo, sha, path))
            print(f"    测 {path}（取自修复提交）")
    finally:
        if tb_fix:
            tb_fix.unlink(missing_ok=True)

    (d / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    _patch_generated_versions(d)       # 第三层病因先补（Day29）——补的文件进初始 commit
    # 布雷即验雷：装弹态必须红，且红必须是"病因红"——缺文件/缺依赖的环境红
    # 禁止开炮（首版教训：环境红混进指控集 → Agent 无病可修，4 发空包弹）
    acc = []
    for t in test_paths:
        r = subprocess.run([PY, "-m", "pytest", "-q", "-o", "addopts=", t], cwd=d, text=True,
                           capture_output=True, encoding="utf-8", errors="replace",
                           env=_task_env(d))
        out = r.stdout or ""
        tail = (out.strip().split("\n") or [""])[-1][:160]      # 摘要尾巴进错误——证据不许销毁
        # 引擎分诊（事故三）：pytest 没跑起来≠绿——ini 的 addopts 可要求本机
        # 没装的插件，引擎报 unrecognized arguments 退出，零 FAILED 行
        # 曾被误判"父提交不犯这病"，六脉全冤判。no tests ran 同罪；
        # collection error 同罪（Day27：schedule 矿 1 error 被 arm 误判"全绿"——
        # bench 的 verify_one 昨天已修同款，arm 是同族调用点漏网又一例）
        if any(sig in out for sig in ("unrecognized arguments", "ERROR: usage",
                                      "no tests ran", "error during collection",
                                      "ERROR: collecting")):
            shutil.rmtree(d, ignore_errors=True)
            raise RuntimeError(f"{label}：测试引擎没启动（{tail}）——环境红，禁止开炮")
        for env_sig in ("FileNotFoundError", "ModuleNotFoundError", "ImportError"):
            if env_sig in out:
                shutil.rmtree(d, ignore_errors=True)
                raise RuntimeError(
                    f"{label}：装弹残缺（{env_sig}——测试因缺文件/缺依赖而红，非病因），"
                    f"禁止开炮。检查抓取清单或依赖")
        acc += extract_failed(out)
    if not acc:
        shutil.rmtree(d, ignore_errors=True)
        raise RuntimeError(f"{label}：装弹态全绿（{tail}）——任务无效，弃")
    # 指控溯源（Day27 冤案：#506 的指控 test_until_time 是父提交上的 flaky 顺路红
    # ——凌晨时段触发，与修复提交治的病（test_at_time）零交集。Agent 拿假指控
    # 修 until 逻辑 45k tokens 打空。复核：指控 ∩ 修复提交触碰的测试，空 = 弃）
    parent_texts = {}
    for path in test_paths:
        arc = d / ".prey_parent_tests" / path
        if arc.exists():
            parent_texts[path] = arc.read_text(encoding="utf-8", errors="replace")
    touched = _touched_tests(commit, parent_texts)
    if touched and not any(re.search(rf"{re.escape(t)}\b", a) for a in acc for t in touched):
        shutil.rmtree(d, ignore_errors=True)
        raise RuntimeError(
            f"{label}：指控顺路红（指控 {acc} 与修复提交触碰的测试 {sorted(touched)} "
            f"零交集——父提交上的 flaky/无关红冒充指控书），任务无效，弃")
    print(f"    指控集（{len(acc)}）：{acc}")

    (d / ".prey_armed").write_text(
        json.dumps({"tests": test_paths, "accusations": acc}, ensure_ascii=False),
        encoding="utf-8")
    subprocess.run(["git", "init", "-q", "."], cwd=d)
    subprocess.run(["git", "add", "-A"], cwd=d)
    subprocess.run(["git", "commit", "-qm", f"prey armed: {label} @parent {parent[:10]}"],
                   cwd=d)
    return d, test_paths


def hunt(d, test_paths, label):
    """跑杀：独立子进程 + 外壳终审 + 刀口面积。目标 = 装弹记录的指控书文件。
    全程输出落盘 hunt.log——猎杀过程不许只活在内存里（parse-227 复验翻车
    43k tokens 无改动，事后想验尸连现场都没有，和六天悬案同病）。"""
    target = test_paths[0]                    # 指控书第一个文件即猎杀目标
    env = _task_env(d)                        # src 布局注入 + 输出端编码疫苗（Day29）
    # 自啄修复（第九矿 #732 补枪实锤）：上轮 hunt.log 残留 → debug_agent 的
    # git 干净检查拦下自己（0 token 秒退假战果）。log 是覆盖写语义，跨轮残留
    # 只会污染检查——开枪前清场
    (Path(d) / "hunt.log").unlink(missing_ok=True)
    print(f"  ▶ 开枪 {label}（目标 {target}）")
    r = subprocess.run([PY, str(DEBUG_AGENT), target], cwd=d, text=True,
                       capture_output=True, encoding="utf-8", errors="replace",
                       timeout=1200, env=env)
    out = (r.stdout or "") + (r.stderr or "")
    (Path(d) / "hunt.log").write_text(
        f"$ python debug_agent.py {target}\n{out}", encoding="utf-8", errors="replace")
    # token 账全轮累计（Day34 口径 bug 实锤：search 只抓首轮'消耗 N'行——
    # 多外壳轮时上下文逐轮翻倍（1x→2x→3x），只记首轮把三杀 291,787 记成
    # 47,178。经济账必须诚实——低报 6 倍的账目会误导预算决策）
    tokens = sum(int(m[0]) for m in TOKEN_RE.findall(out)) or None

    # 外壳终审：亲跑全量测试（不信自述）——is_green 教训：no tests ran ≠ 绿
    # -o addopts= 同装弹（事故三：引擎启动失败会让终审判卷变瞎）
    v = subprocess.run([PY, "-m", "pytest", "-q", "-o", "addopts=", target], cwd=d, text=True,
                       capture_output=True, encoding="utf-8", errors="replace", env=env)
    vout = v.stdout or ""
    failed = extract_failed(vout)
    n_pass = len(re.findall(r"passed", vout))
    # 判定接 is_green 正源（Day32 第五方言 xfailed：旧裸子串 "failed" not in
    # 撞上 "2 xfailed"（预期失败=合法绿态）误判 FAIL(0红)——is_green 已修
    # 形态匹配（Day30 五雷），但本调用点没跟上，同族漏网又一例：
    # Day25 军规"修 bug 要 grep 全部同族调用点"的再实证）
    from debug_agent import is_green
    verdict = "PASS" if (is_green(vout) and n_pass > 0) else f"FAIL({len(failed)}红)"
    diff = subprocess.run(["git", "diff", "--stat"], cwd=d, text=True,
                          capture_output=True, encoding="utf-8").stdout.strip()
    diff = diff.split("\n")[-1] if diff else "无改动"
    print(f"    终审：{verdict} · {tokens or 0:,} tokens · 刀口 {diff}")
    return {"tokens": tokens, "verdict": verdict, "note": diff}


def write_report(results):
    lines = ["# 真实开源修复率（SWE-bench 配方·双矿：python-slugify + parse）", "",
             "预注册判定：PASS = 装弹指控集全部转绿且无新失败（外壳终审亲测，不采信 Agent 自述）",
             "每杀独立子进程（编辑准入疫苗每杀重置）；指控集与刀口全记录备查。", "",
             "> 事故记录：首版装配只抓 .py，test_readme_examples 依赖的 README.md 缺失——",
             "> 环境红混进指控集，4 发空包弹（~17 万 tokens 打空，判无效不计分）。",
             "> 修复：全树抓取 + 装弹环境自检（FileNotFoundError/ModuleNotFoundError = 禁止开炮）。",
             "> 事故二：#208/#203 六天\"网络轮盘\"实为 HTTP 422——上游 force-push 改写历史，SHA 已死。",
             "> 错误分类漏了 404/422（永久失败）被当网络抖动重试。修复后矿脉已铲的判定秒出。",
             "> 事故三：parse 矿六脉首装全判\"父提交不犯这病\"——实为 pytest 压根没跑起来",
             "> （pyproject 注入 --cov 需本机没装的插件，零 FAILED 行被当\"全绿\"）。冤案平反：",
             "> 修法=装弹环境修平（剥离 addopts）+ 引擎分诊（unrecognized arguments/no tests ran≠绿）+ 摘要尾巴入错误。",
             "> python-slugify 矿定格 3/3（两主脉被上游铲除，样本量封顶）——",
             "> 换矿第二脉 r1chardj0n3s/parse（零依赖纯 Python + 经典线性史，六脉同配方）。",
             "",
             "| 猎 | issue / 病型 | tokens | 判定 | 备注 |", "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['issue']} | {r['tokens'] or 0:,} | "
                     f"{r['verdict']} | {r['note']} |")
    passes = [r for r in results if r["verdict"] == "PASS"]
    lines += ["", f"**真实修复率：{len(passes)}/{len(results)}**（含手工两杀）", "",
              f"> 生成时间 {time.strftime('%Y-%m-%d %H:%M')} · 判定解读由人写（数据不说话，人说话）"]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n报表：{REPORT}")


def _results_from_state(st):
    """报表从历史状态重建——arm 重跑不许让战果失忆（已杀记录永久计入）"""
    results = list(DONE)
    for _repo, sha, label in TASKS:
        e = st.get(sha[:10])
        if isinstance(e, dict) and e.get("stage", "").startswith("killed:"):
            results.append({"id": f"batch-{sha[:10]}", "issue": label,
                            "verdict": e["stage"].split(":", 1)[1],
                            "tokens": e.get("tokens"), "note": e.get("note", "")})
    return results


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    st = load_state()
    results = _results_from_state(st)
    for repo, sha, label in TASKS:
        tid = sha[:10]
        # 永久无效（父提交无病/修复无测试）：判定是确定性的，重试纯属浪费抓取
        if isinstance(st.get(tid), dict) and st[tid].get("stage") == "arm-fail-permanent":
            print(f"  ⏭️ {label} 永久无效（历史判定），跳过")
            continue
        if mode != "--kill":
            try:
                d, tests = arm(repo, sha, label)
                if not (isinstance(st.get(tid), dict)
                        and st[tid].get("stage", "").startswith("killed:")):
                    st[tid] = {"stage": "armed", "tests": tests}   # 已杀状态不许覆写
                    save_state(st)
            except Exception as e:
                msg = str(e)
                permanent = ("任务无效" in msg) or ("不含测试" in msg)
                st[tid] = {"stage": "arm-fail-permanent" if permanent else "arm-fail",
                           "error": msg}
                save_state(st)
                print(f"  ⛔ {label} 装弹失败：{msg}" + ("（永久，不再重试）" if permanent else ""))
                continue
        elif not (isinstance(st.get(tid), dict) and st[tid].get("stage") == "armed"):
            print(f"  ⏭️ {label} 未装弹，跳过杀")
            continue
        if mode == "--arm":
            continue
        # 战果保护（Day28 事故：typo 误入全流程模式 --kil，10 个已杀任务被 0-token
        # 重杀——零子弹成本（第 0 轮自检早退）但 state 的 token 经济学数据被覆写为
        # None。全流程模式对已杀任务直接跳过重杀；显式 --kill 本就不收已杀）
        if isinstance(st.get(tid), dict) and st[tid].get("stage", "").startswith("killed:"):
            print(f"  ⏭️ {label} 已杀（历史战果受保护），不重杀")
            continue
        d = WORK / tid
        res = hunt(d, st[tid]["tests"], label)
        res.update({"id": f"batch-{tid}", "issue": label})
        results.append(res)
        st[tid].update({"stage": f"killed:{res['verdict']}",
                        "tokens": res["tokens"], "note": res["note"]})
        save_state(st)
        write_report(results)
    write_report(results)


if __name__ == "__main__":
    main()
