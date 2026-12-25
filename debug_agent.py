"""debug_agent.py — 调试 Agent：红测试进，绿测试出（SWE-agent 迷你版）

用法：.venv\\Scripts\\python debug_agent.py test_debug_target.py
外壳三步：① 喂失败报告 → ② Agent 定位/修复/自验 → ③ pytest 裁决，红就再来
铁律：测试是唯一裁判 / 最小修改 / 工作区干净起跑（修砸可回滚）
"""

import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from llm import MODEL, chat  # noqa: F401  (组合根惯例：模型声明在此)
from loop import run_loop
from tools import TOOLS, TOOL_FUNCS, tool_to_schema


# ---------- 专用工具：跑测试（白名单刀——固定命令，无确认门，比 run_command 安全） ----------
def run_tests(target=""):
    """跑 pytest 测试并返回完整输出——这是你的眼睛和唯一裁判

    Args:
        target: 测试文件名（如 test_debug_target.py），留空跑全量哨兵
    """
    cmd = [sys.executable, "-m", "pytest", "-q"] + ([target] if target else [])
    r = subprocess.run(cmd, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL,  # 防句柄继承（stdio 死锁课的肌肉记忆）
                       timeout=600)
    out = (r.stdout + r.stderr)[-3000:]      # 报文截断：不许裸奔进上下文
    return f"$ {' '.join(cmd)}\n{out}"


DEBUG_TOOLS = [t for t in TOOLS if t["function"]["name"] in
               ("read_file", "write_file", "str_replace", "list_dir", "grep",
                "now", "search_memory")]   # grep：多文件定位的望远镜（Day21 新刀）
DEBUG_TOOLS.append(tool_to_schema(run_tests))


# ---------- 假设树 scratchpad（缺点 #6：B6 无工作记忆 + A3 方向未锁定漫游） ----------
# 验尸实证：双星反斜杠 36 圈漫游，护栏每轮触发但推不动——"没有方向"不是提示能治的，
# 是状态缺失。LLM 上下文原生记忆会"忘"排除过的方向；结构化外置让"当前候选/已排除"
# 变成每轮可见的诊断状态。内存态（进程单任务生命周期）+ 调用打印进 hunt.log 可验尸。
_HYPOTHESES = []


def _hypotheses_view():
    if not _HYPOTHESES:
        return "（诊断状态为空——还没有任何候选假设）"
    active = [h for h in _HYPOTHESES if h["status"] != "ruled_out"]
    ruled = [h for h in _HYPOTHESES if h["status"] == "ruled_out"]
    parts = []
    if active:
        parts.append("候选假设：\n" + "\n".join(
            f"  [{h['status']}] {h['content']}" for h in active))
    if ruled:
        parts.append("已排除（不许重复探索）：\n" + "\n".join(
            f"  ✗ {h['content']}" for h in ruled))
    return "\n".join(parts)


def note_hypothesis(content, status="active"):
    """记录/更新诊断假设——结构化 scratchpad，防漫游与重复探索

    Args:
        content: 假设内容（一句话病因，如"terminal star run 的 ** 处理漏了内部目录"）
        status: active=待验证 / ruled_out=已证伪（禁止再探索）/ confirmed=已证实
    """
    for h in _HYPOTHESES:
        if h["content"] == content:
            h["status"] = status
            print(f"    🧠 假设更新 [{status}]: {content[:70]}")
            break
    else:
        _HYPOTHESES.append({"content": content, "status": status})
        print(f"    🧠 假设新增 [{status}]: {content[:70]}")
    return f"已记录。当前诊断状态：\n{_hypotheses_view()}\n（继续验证或排除；修好后把命中假设标 confirmed）"


def _arm_debug_tools():
    """把 run_tests/note_hypothesis 装进厨房（DEBUG_TOOLS 菜单点它们）。
    不在模块层注册：import 副作用会污染 tools 的全局注册表——
    test_context 的菜单/厨房一致性哨兵会把污染当事故抓出来（Day19 实锤）。
    scratchpad 总开关（TINYHARNESS_NO_SCRATCHPAD）：A/B 实验用——关掉时
    菜单和厨房都不挂，行为回到 Day29 状态。"""
    TOOL_FUNCS["run_tests"] = run_tests
    if not os.environ.get("TINYHARNESS_NO_SCRATCHPAD"):
        TOOL_FUNCS["note_hypothesis"] = note_hypothesis
        if not any(t["function"]["name"] == "note_hypothesis" for t in DEBUG_TOOLS):
            DEBUG_TOOLS.append(tool_to_schema(note_hypothesis))   # 幂等：重复 arm 不膨胀菜单

_RULE6 = (
    "6. 诊断先立假设——读代码前先用 note_hypothesis 写下 1~3 个候选病因"
    "（哪怕靠猜），每验证一个：证伪就标 ruled_out（已排除方向不许重复探索），"
    "证实就标 confirmed 再下刀。没有假设清单的阅读是无方向漫游"
    "（实测 36 圈空转的死法）。"
)
# 铁律 6 跟随 scratchpad 开关（A/B 实验 switch 必须切干净：只摘菜单不摘 prompt，
# Agent 照 prompt 点菜 → KeyError 崩进程——A 组首轮实弹暴露）
SYSTEM_PROMPT = (
    "你是调试专家。用户会给你失败的 pytest 输出，你的任务是定位 bug 并修复，"
    "然后调用 run_tests 验证，直到全绿。\n"
    "铁律：\n"
    "1. 测试是唯一裁判——run_tests 全绿才算修好，禁止口头宣布完成。\n"
    "2. 最小修改——只改导致失败的源代码，不许顺手重构。\n"
    "3. 只修源文件，禁止修改测试文件让测试变绿（那是作弊，会被发现）。\n"
    "3.5 批量调研——读代码的每一圈尽量同圈并发调用多个工具"
    "（一次读 3~4 个文件/多路 grep），不许一圈只读一个文件慢慢来："
    "12 圈预算里 11 圈在读是实测死法（上下文翻倍耗尽预算）。\n"
    "4. 收工总结的最后一行以「处方：」开头，用一句话总结修法——"
    "它会进病历库供未来同款病历复诊（没有这行，归档的处方会是废纸）。\n"
    "5. 手术纪律，两条：a) 多雷串行——多个独立红测试一颗一颗修，修一颗 "
    "run_tests 验一颗（并发下刀实测 2 红变 13 红）；b) 大刀分段——预估改动"
    "超过 8 行时，先列不超过 3 步的分段计划（每步改哪/怎么改/怎么验），"
    "然后立刻写第一步，写完 run_tests 再写第二步。禁止'全部想清楚才动笔'："
    "中等复杂度的重构里只读不写是实测死法（36 圈耗尽的复杂度墙）。\n"
    + (_RULE6 if not os.environ.get("TINYHARNESS_NO_SCRATCHPAD") else "")
)

MAX_DEBUG_ROUNDS = 3   # 外壳轮次上限（每轮内部引擎还有自己的预算）

_SYMPTOM_HYPO = (
    "诊断纪律：复现红之后、读源码之前，先用 note_hypothesis 写 1~3 个候选"
    "病因（哪怕猜）；验证中证伪就标 ruled_out（已排除方向不许重复探索）。"
    "没有假设的阅读是无方向漫游（实测死法）。\n"
)
SYMPTOM_PROMPT = (
    "你是调试专家，按两阶段工作：\n"
    "阶段一（复现）：根据用户的症状描述，用 write_file 创建 test_repro.py，"
    "写一个最小复现测试（只断言正确期望值，不猜内部实现），"
    "然后 run_tests 跑它确认是红的——红 = 症状复现成功。\n"
    "复现测试必须含正例和负例：正例复现症状；负例从症状反推"
    "'修复不该过度'的方向（症状说 X 不该发生，修复后要确认合法输入"
    "仍被正确处理、该拒绝的仍被拒绝）——负例是防修法放宽过头的哨兵。\n"
    "阶段二（修复）：定位源码 bug，最小修改修复，run_tests 直到复现测试全绿。\n"
    + (_SYMPTOM_HYPO if not os.environ.get("TINYHARNESS_NO_SCRATCHPAD") else "")
    + "铁律：测试是唯一裁判；先复现后探索——写复现测试前禁止大范围读源码"
    "（症状模式实测死法：先看别人测试怎么写，探索吃光预算没写一行测试）；"
    "只修源码，禁止改复现测试的期望值（那是作弊）；"
    "修完跑全量哨兵确认没弄坏别的。"
)


def symptom_mode(symptom):
    """症状模式：症状描述进 → Agent 自己造复现测试 → 修到绿（TDD 式调试）"""
    _arm_debug_tools()
    dirty = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("⛔ 工作区不干净，先 commit 或 stash：")
        print(dirty[:300])
        return

    messages = [{"role": "system", "content": SYMPTOM_PROMPT},
                {"role": "user", "content": f"症状：{symptom}\n请先复现，再修复。"}]
    # 症状模式专用护栏组合（#6 改进版）：repro 护栏逼阶段一（写复现测试），
    # 刀口护栏管阶段二（修源码的预算）——通用护栏被 267 实战证明会被无视，换更强的
    # 圈数 16→28：症状模式工作量 ≈ 红测试 2 倍（设计+写+跑+读+修+迭代）
    # 假设护栏（Day30 #6）：症状模式同样治"忘了记假设"；
    # 动笔护栏（Day33 #732）：症状模式同样治规划瘫痪
    run_loop(messages, DEBUG_TOOLS, max_rounds=28,
             on_round=_round_policies(_repro_guardrail_factory,
                                      _hypothesis_guardrail_factory,
                                      _draft_guardrail_factory,
                                      _knife_guardrail_factory))

    # 终审：复现测试存在且绿 + 全量哨兵绿（外壳不采信模型自述）
    print("\n———— 外壳终审 ————")
    if not Path("test_repro.py").exists():
        print("❌ 未创建复现测试 test_repro.py")
        return
    repro = run_pytest("test_repro.py")
    full = run_pytest("")
    print(f"复现测试：{'✅ 绿' if is_green(repro) else '❌ 仍红'}")
    print(f"全量哨兵：{'✅ 绿' if is_green(full) else '❌ 红'}")
    if is_green(repro) and is_green(full):
        print("🎉 症状模式闭环成功：症状 → 复现（红）→ 修复（绿）。git diff 看手术：")
        subprocess.run(["git", "diff"])


# ---------- 监督模式（--watch）：会复利的随队队医 ----------
ERROR_PAT = re.compile(r"Traceback|Error|Exception|CRITICAL|FATAL")
WATCH_OK_LINES = 20      # 连续 N 行正常输出 = 监督通过（长跑程序没有"跑完"的概念）
MAX_FIXES = 3            # 队医自己的圈数阀：修不好就放手报警
CASEBOOK = Path(__file__).resolve().parent / "notes" / "bugcases"   # 绝对锚定：外来猎物 cwd 下不迷路

WATCH_PROMPT = (
    "你是值班工程师。你监督的程序运行中崩溃了，报错栈已附上。"
    "请读源码定位根因，做最小修改修复——程序应对坏数据容错或跳过"
    "（跳过该批并打日志是合法修法），不许删除报错行来假装正常。"
    "修完说明你的修法和理由，最后一行以「处方：」开头，"
    "用一句话总结修法——它会进病历库，供未来同款病历复诊。"
)


def audit_test_changes():
    """防作弊机器裁判：测试文件只许追加（+行），删断言（-行含 assert）= 篡改"""
    names = subprocess.run(["git", "diff", "--name-only"],
                           capture_output=True, text=True).stdout.split()
    for f in [n for n in names if n.startswith("test_")]:
        d = subprocess.run(["git", "diff", f], capture_output=True, text=True).stdout
        tampered = [l for l in d.split("\n") if l.startswith("-") and "assert" in l]
        if tampered:
            return f, tampered
    return None, None


MIN_SYMPTOM_OVERLAP = 2   # D组字据：症状词重合不足 = 疑似病例，不进处方通道


def load_casebook(crash):
    """分诊：按症状挑最像的病历，只带回处方一行（不注入全文）。
    全文注入的教训（对照实验 3× 负优化字据）：注入的信息密度必须高于它占的空间。
    规则：病种不符不选 / 无处方段的旧卡不选 / 未结案卡不选——没验证过的数据不进机器通道。
    D组字据：弱匹配（重合 < 2 词）闭嘴——疑似病例不进处方通道，方向错的处方再小也是负资产。"""
    if not CASEBOOK.exists():
        return None
    err_line = [l.strip() for l in crash.split("\n") if l.strip()][-1]
    err_type = err_line.split(":")[0]
    words = set(re.findall(r"[\w\u4e00-\u9fff]+", err_line)) - {err_type}
    best, best_score = None, 0
    for card in sorted(CASEBOOK.glob("*.md")):
        text = card.read_text(encoding="utf-8")
        if err_type not in text:
            continue                    # 硬条件：病种不符，直接过
        if "## 处方" not in text:
            continue                    # 旧格式卡未数字化：不注入
        # 切分要跳过标题行本身（“## 处方（复诊只读这段）”的后缀不许混进处方）
        rx = text.split("## 处方", 1)[1].split("\n", 1)[1].split("##", 1)[0].strip()
        if not rx or rx.startswith("（未结案"):
            continue                    # 未结案：处方未经测试验证
        symptom_block = text.split("## 症状", 1)[1].split("\n", 1)[1].split("##", 1)[0]
        # 只跟卡里自己的错误行比（症状对症状）——整块 traceback 里混着行号/文件名脚手架，
        # "line 9" 会让崩溃词"9"假命中（哨兵抓的实锤）
        err_in_card = next((l.strip() for l in symptom_block.split("\n")
                            if l.strip().startswith(err_type)), "")
        score = sum(1 for w in words if w in err_in_card)
        if score > best_score:          # 软排序：症状关键词重合度
            best, best_score = rx, score
    if best_score < MIN_SYMPTOM_OVERLAP:
        return None                     # 疑似病例：宁可沉默，不给方向存疑的处方
    return best


def save_casecard(target, crash, answer):
    """修好归档病例卡：处方段（复诊只读它）+ 完整复盘（给人深读）。
    圈数耗尽的答案照存但标未结案——loader 会跳过它（没验证的数据不进机器通道）。
    防污染门设在函数本体——红测试/监督/症状所有归档路径一夫当关（自测抓的洞：
    原门只挡 _archive_kill，watch_mode 的归档漏在外面）。"""
    if os.environ.get("TINYHARNESS_NO_CASEBOOK"):
        return None, "未归档（bench 复验防污染门）"
    CASEBOOK.mkdir(parents=True, exist_ok=True)
    last = [l.strip() for l in crash.split("\n") if l.strip()][-1]
    err_type = last.split(":")[0]
    cid = datetime.now().strftime("BC%m%d%H%M")
    exhausted = answer.startswith("(圈数耗尽") or "圈数耗尽" in answer[:50]
    m = re.search(r"^处方[：:]\s*(.+)$", answer, re.M)
    if exhausted:
        rx = "（未结案：圈数耗尽，处方未经测试验证，待人工提炼）"
    elif m:
        rx = m.group(1).strip()
    else:
        rx = answer.strip().split("\n")[0][:80]   # 兜底：首行截 80 字
    # 完整复盘段剥掉尾部的处方行——处方已单列一段，原文再带一遍是复读（自测抓的 wart）
    body = re.sub(r"^处方[：:]\s*.+$\n?", "", answer, flags=re.M).rstrip() or answer
    card = CASEBOOK / f"{cid}_{err_type}.md"
    n = 2
    while card.exists():                       # 同分钟同病种双卡：加序号防覆盖
        card = CASEBOOK / f"{cid}_{n}_{err_type}.md"
        n += 1
    card.write_text(
        f"# 病例 {cid}：{err_type}\n\n"
        f"## 处方（复诊只读这段）\n{rx}\n\n"
        f"## 症状（报错栈末段）\n```\n{crash[-600:]}\n```\n\n"
        f"## 涉及程序\n{target}\n\n"
        f"## 根因与修法（完整复盘，供人深读）\n{body}\n",
        encoding="utf-8")
    return card, ("未结案" if exhausted else "含处方")   # 归档事件由调用方 emit（跑批 collector 要收）


def watch_mode(target, on_event=None):
    """监督模式：盯着程序跑，异常冒头就抓，修复后重启，连续健康即通过。
    on_event(kind, text)：事件直播回调（Web 端接 SSE）；默认 print——终端兼容。"""
    _arm_debug_tools()
    emit = on_event or (lambda kind, text: print(text))
    dirty = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        emit("watch", f"⛔ 工作区不干净，先 commit 或 stash：\n{dirty[:300]}")
        return False

    fixes, last_crash, answer = 0, None, None
    while fixes < MAX_FIXES:
        emit("watch", f"▶ 启动 {target}，开始监督（第 {fixes + 1} 段）...")
        proc = subprocess.Popen(
            [sys.executable, target], text=True,
            encoding="utf-8", errors="replace",   # 读端钉死 UTF-8：与输出端疫苗配对（成对编码契约）
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"})  # 输出端疫苗
        ok, suspicious = 0, []
        for line in proc.stdout:               # 实时逐行读：监督者的眼睛
            emit("watch", f"  | {line}")
            if ERROR_PAT.search(line):
                suspicious.append(line)        # 只是嫌疑：打印错误文本 ≠ 发生崩溃
                continue
            suspicious = []                    # 错误行后又见正常输出 = 活着，洗清嫌疑
            ok += 1
            if ok >= WATCH_OK_LINES:
                emit("watch", f"✅ 连续 {WATCH_OK_LINES} 行无异常——监督通过（修复 {fixes} 次后自愈）")
                proc.terminate()
                if fixes > 0 and last_crash and answer:
                    card, status = save_casecard(target, last_crash, answer)  # 修好的病归档复利
                    if card:
                        emit("watch", f"📋 已归档病例卡：{card}（{status}）")
                return True
        # 流到 EOF：进程宣判——退出码是运行时的唯一裁判
        rc = proc.wait()
        if rc != 0 and suspicious:
            crash = "".join(suspicious)[-2000:]   # 真崩：嫌疑行就是报错栈
        elif rc != 0:
            crash = f"(进程静默崩溃，退出码 {rc})"
        else:
            emit("watch", "程序正常退出（不是长跑程序）。监督结束。")
            return True

        last_crash = crash
        fixes += 1
        card = load_casebook(crash)            # 分诊：症状选卡，只带回处方
        if card:
            emit("watch", f"📋 病历库对症命中——历史处方一行喂给 Agent")
        messages = [{"role": "system", "content": WATCH_PROMPT},
                    {"role": "user", "content":
                     f"程序 {target} 崩溃，报错栈：\n{crash}\n"
                     + (f"\n既往病历处方（此前修过同款病）：{card}\n请参考执行修复。"
                        if card else "请定位修复。")}]
        answer = run_loop(messages, DEBUG_TOOLS, max_rounds=12,
                          on_event=emit)       # 修复过程事件与监督直播合流
        bad_file, _ = audit_test_changes()     # 防作弊终审
        if bad_file:
            emit("watch", f"🚨 防作弊裁判：{bad_file} 的断言被删改！"
                          f"git checkout -- {bad_file} 回滚。")
            return False
        # 修复完成 → 循环顶部重启程序继续监督

    emit("watch", f"😢 修了 {MAX_FIXES} 次仍在崩——队医放手，人工接管。最后报错：\n{last_crash}")
    return False


def run_pytest(target):
    """外壳自己的裁决跑（和 run_tests 同源，不经过模型）。
    stderr 必须并入——pytest 的 usage error 全走 stderr（事故四：#223 哑火，
    .pytest.ini 的 --cov 注入让引擎启动失败，错误全在 stderr 而 stdout 为空，
    空报告被 is_green 判绿 → 第 0 轮"全绿"早退，0 tokens 无改动）"""
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"] + ([target] if target else []),
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    return (r.stdout or "") + (r.stderr or "")


def is_green(report):
    low = report.lower()
    # 空报告不是绿（金标准 Day30 第四雷）：stdout+stderr 全空 = 管道断裂/
    # 超时哑火——正常跑 pytest 至少有摘要行。fail-closed
    if not low.strip():
        return False
    # 空收集不是绿："no tests ran" 意味着什么都没验证
    if "no tests ran" in low:
        return False
    # 全跳过不是绿（自测 Day32 陷阱一咬雷——"no tests ran" 的孪生形态）：
    # skipped>0 且 passed==0 = 指控全被 skip 掩护、零验证却判绿 →
    # 第 0 轮自检 0 token 早退"宣布修好"（skip 掩护型假痊愈）
    m_skip = re.search(r"(\d+) skipped\b", low)
    m_pass = re.search(r"(\d+) passed\b", low)
    if m_skip and (not m_pass or int(m_pass.group(1)) == 0):
        return False
    # 状态行形态匹配（金标准 Day30 第五雷：裸子串 "failed" 查原文会漏大写
    # FAILED 行——大小写不对称，实战靠 -q 摘要的小写计数巧合兜底；统一
    # lower 裸查又会被 fail/error 命名的 PASSED 行误伤。治两风险的唯一
    # 出路：只认计数/行首形态，不认裸子串）
    if re.search(r"(?m)^\s*(sub)?failed\b", low):                 # FAILED/SUBFAILED 行首
        return False
    if re.search(r"\b\d+ (sub)?failed\b", low):                   # 摘要计数 "N failed"
        return False
    if re.search(r"\b\d+ errors?\b", low) or "error during collection" in low \
            or "unrecognized arguments" in low or "error:" in low:
        return False
    return True


# ---------- 下刀时机护栏（E菜：处方治"往哪修"，护栏治"何时动手"）----------
# parse-227 验尸：失败轮 read 31 次 / str_replace 0 次（12 圈漫游耗尽零修改），
# 成功轮 read 34 / str_replace 1（读完就手术）——读的量一样，差在下刀时机。
# 行为稳定器的覆盖面从"方向"扩到"时机"：探索累计 N 次仍零修改 → 注入收敛提示。
READ_TOOLS = ("read_file", "grep", "list_dir")
WRITE_TOOLS = ("write_file", "str_replace")
GUARDRAIL_BUDGET = 10       # 累计读 N 次仍零修改 → 触发（只触发一次，不唠叨）


def _guardrail_factory():
    """每个 run_loop 会话配一个护栏实例（一次性触发）。
    返回 on_round 回调——机制在 loop.py（记账+注入），策略在这里。"""
    fired = {"done": False}

    def on_round(tool_counts):
        if fired["done"]:
            return None
        reads = sum(tool_counts.get(t, 0) for t in READ_TOOLS)
        writes = sum(tool_counts.get(t, 0) for t in WRITE_TOOLS)
        if reads >= GUARDRAIL_BUDGET and writes == 0:
            fired["done"] = True
            return (f"【护栏】你已读了 {reads} 处代码、尚未做任何修改。"
                    "若已定位根因：立即用 str_replace 做最小修改并 run_tests 验证；"
                    "若尚未定位：先用一段话总结当前证据、锁定最可疑的一处——"
                    "禁止继续扩大阅读范围。")
        return None

    return on_round


def _draft_guardrail_factory():
    """动笔护栏（#732 复杂度墙验尸：两轮 112k tokens 36 圈零动笔——方向全对、
    预算够、就是不敢写）。护栏 A（下刀时机）给的是命令"下刀"，本护栏给的是
    **方法**：大刀分段术——列 ≤3 步计划 → 立刻写第一步（骨架也行）→ 验证 →
    下一步。治规划瘫痪。触发线 12 次读（比护栏 A 的 10 深——两护栏差异化），
    只触发一次。"""
    fired = {"done": False}

    def on_round(tool_counts):
        if fired["done"]:
            return None
        reads = sum(tool_counts.get(t, 0) for t in READ_TOOLS)
        writes = sum(tool_counts.get(t, 0) for t in WRITE_TOOLS)
        if reads < 12 or writes > 0:
            return None
        fired["done"] = True
        return ("【动笔护栏】你已读了 12 处、还没写下一行代码——这是'大刀前的规划瘫痪'。"
                "现在做两件事：1) 列不超过 3 步的分段计划（每步改哪/怎么改/怎么验）；"
                "2) 立刻写出第一步——哪怕只是函数骨架或不完整版本，写完就 run_tests，"
                "再写第二步。空白文件比完美计划值钱（36 圈只读不写是实测死法）。")

    return on_round


def _hypothesis_guardrail_factory():
    """假设护栏（缺点 #6 三件套之二）：工具治"有地方记"，prompt 治"知道要记"，
    本护栏治"忘了记"——读 ≥6 处而诊断状态为空 = 无方向漫游的前兆
    （双星验尸：36 圈空转全程没有一条候选病因被写下）。只对空清单唠叨。"""
    fired = {"n": 0}

    def on_round(tool_counts):
        if os.environ.get("TINYHARNESS_NO_SCRATCHPAD"):
            return None
        reads = sum(tool_counts.get(t, 0) for t in READ_TOOLS)
        if reads < 6 or _HYPOTHESES:
            return None
        fired["n"] += 1
        if fired["n"] == 1:
            return ("【假设护栏】你已读了 6 处代码，但 note_hypothesis 一次都没用——"
                    "诊断状态还是空的。立刻写下 1~3 个候选病因（哪怕靠猜）："
                    "猜错可以标 ruled_out 排除掉，空着就是漫游。")
        return ("【假设护栏·最后警告】诊断状态仍为空。写下候选病因是继续阅读的前置条件"
                "——没有假设，读到圈数耗尽也不会有方向。")

    return on_round


# ---------- 第二道护栏：刀口预算（治"下多稳"——第一道治"何时下刀"）----------
# 护栏实验第 2 发 +8/-2（标准刀 4 倍宽）：被推下刀后改动仍可能过宽。铁律 2
# （最小修改）从口头约束升级为机制干预。预算 12 = 上游九杀金刀的分布上限；
# 效度实验可用 TINYHARNESS_KNIFE_BUDGET 压线（如 6）逼它真实触发。


def _env_int(name, default):
    """环境变量读整数——坏值回落默认并留痕（自测抓的裸奔：非数字直接崩）"""
    raw = os.environ.get(name)
    try:
        return int(raw) if raw is not None else default
    except ValueError:
        print(f"⚠️ {name}={raw!r} 不是数字——回落 {default}")
        return default


KNIFE_BUDGET = _env_int("TINYHARNESS_KNIFE_BUDGET", 12)


def _diff_lines():
    """当前工作区刀口行数（git diff --numstat 求和；未跟踪新文件不计——盲区已记档）"""
    r = subprocess.run(["git", "diff", "--numstat"], capture_output=True, text=True)
    total = 0
    for line in (r.stdout or "").splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[0].isdigit():
            total += int(parts[0]) + int(parts[1])
    return total


def _knife_guardrail_factory():
    """刀口护栏：动刀后 diff 超预算且未收工 → 提示收刀（一次性）。
    未动刀不管（那是第一道的辖区）——两道护栏各管一段。
    回退建议只提 str_replace/write_file——Agent 工具白名单里没有
    run_command，开 git checkout 的空头支票它兑现不了。"""
    fired = {"done": False}

    def on_round(tool_counts):
        if fired["done"]:
            return None
        writes = sum(tool_counts.get(t, 0) for t in WRITE_TOOLS)
        if not writes:
            return None
        total = _diff_lines()
        if total > KNIFE_BUDGET:
            fired["done"] = True
            return (f"【刀口护栏】当前 diff 已 {total} 行（预算 {KNIFE_BUDGET}）。"
                    "铁律是最小修改：检查改动里有没有与红测试无关的部分——"
                    "有就用 str_replace 把无关改动改回去（或 write_file 恢复后只留必要修改）；"
                    "确实都是必要的，立即 run_tests 验证并收工，不要再扩大改动。")
        return None

    return on_round


def _round_policies(*factories):
    """多道护栏合成一个 on_round：先触发先赢（一轮只注入一条，提示不互相踩）"""
    pols = [f() for f in factories]

    def on_round(tool_counts):
        for p in pols:
            nudge = p(tool_counts)
            if nudge:
                return nudge
        return None

    return on_round


def _repro_guardrail_factory():
    """症状模式专用护栏（#6 改进版）：症状模式的"下刀"= 写 test_repro.py。
    实战死法：通用护栏读≥10 零写——症状模式 267 那发无视单次提示继续 grep，
    64k tokens 耗尽没写一行测试。本护栏更早（读≥8）、更强（两段式）、
    目标更明确（写 test_repro.py 而非泛泛"动手"）。"""
    fired = {"n": 0}

    def on_round(tool_counts):
        if Path("test_repro.py").exists() or Path("tests/test_repro.py").exists():
            return None          # 复现测试已立 = 阶段一完成，闭嘴（双口径：Agent 可能按项目惯例写进 tests/）
        reads = sum(tool_counts.get(t, 0) for t in READ_TOOLS)
        if reads < 8:
            return None
        fired["n"] += 1
        if fired["n"] == 1:
            return (f"【症状护栏】你已读了 {reads} 处代码，复现测试 test_repro.py 还不存在。"
                    "立刻用 write_file 写一个最小复现测试（断言正确期望值），"
                    "run_tests 确认它是红的——这是阶段一，禁止继续阅读。")
        return ("【症状护栏·最后警告】仍未创建 test_repro.py。现在就写它——"
                "再拖下去预算耗尽将两手空空。")

    return on_round


def _compress_between_rounds(messages, summarizer=None):
    """轮间压缩（Day34 结构修，#732 四杀验尸：上下文逐轮翻倍 1x→2x→3x，
    第 3 轮只剩 15k 生成额度——病根是账本结构不是模型能力）。
    第 1 轮探索结束后把工具结果大块换成浓缩诊断结论，第 2/3 轮满血手术。
    保留：system / 首轮报告 / 浓缩结论（含假设清单）。
    summarizer 可注入（哨兵用假摘要；默认走诊断摘要版 LLM 调用）。
    压缩失败返回原文（fail-open——压缩是增益不是依赖）。"""
    if len(messages) <= 2:
        return messages
    if summarizer is None:
        def summarizer(dropped):
            text = "\n".join(str(m.get("content") or "")
                             for m in dropped if m.get("content"))
            # 限流窗口避让（第五杀三连跑实锤：第 1 轮 12 圈密集请求后的第 13
            # 发被中转站 QPS 限流——回 HTML 错误页 → JSONDecodeError；2/4s
            # 重试还在限流窗内 → 三通道连败熔断，第 2 轮开场即崩。手动单发
            # 同 payload 成功=大请求无罪，节奏有罪——失败后等 20s 让窗口滑过）
            import time as _t
            for attempt in range(2):
                if attempt:
                    _t.sleep(310)     # 对齐熔断冷却（第六杀：20s 不够——熔断 300s 内全 fail-closed）
                try:
                    resp = chat(
                        model=MODEL,
                        messages=[
                            {"role": "system", "content":
                                "你是诊断压缩器。把调试探索历史浓缩成 300 字以内的"
                                "诊断状态，必须保留：病灶定位、已读过的关键文件与"
                                "结论、已排除方向、下一步计划。直接输出正文。"},
                            {"role": "user", "content": text[:8000]},
                        ],
                        max_tokens=600,
                    )
                    return resp.choices[0].message.content or "(压缩失败)"
                except Exception as e:  # noqa: BLE001 第二次失败才放弃（fail-open）
                    print(f"    （轮间压缩第 {attempt + 1} 次尝试失败：{type(e).__name__}）")
            return None
    system, first_user = messages[0], messages[1]
    summary = summarizer(messages[2:])
    if summary is None:
        return messages
    hypo = ("\n\n当前诊断状态：\n" + _hypotheses_view()) if _HYPOTHESES else ""
    return [system, first_user,
            {"role": "assistant",
             "content": f"（第 1 轮探索已压缩——后续轮基于此结论直接手术，"
                        f"禁止重读已读内容）\n{summary}{hypo}"}]


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else ""
    _arm_debug_tools()

    # 安全带：工作区必须干净——修砸了 git checkout 一键回滚
    dirty = subprocess.run(["git", "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("⛔ 工作区不干净，先 commit 或 stash——修砸了得有回滚路：")
        print(dirty[:300])
        return

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    first_report = ""                    # 原始指控书——归档进病历库的"症状"（Day24 接飞轮）
    answer = ""
    for i in range(MAX_DEBUG_ROUNDS):
        report = run_pytest(target)
        if is_green(report):
            if answer and "圈数耗尽" in answer[:50]:
                # 上轮总结是圈数耗尽的阶段报告，但本轮外壳亲测全绿=手术实际已完成
                # （双雷重验实弹暴露：旧 answer 会让卡错标"未结案"）
                answer = "(外壳本轮亲测全绿确认修复；上轮 Agent 总结为圈数耗尽的阶段性报告)"
            print(f"✅ 测试全绿，无需调试（第 {i} 轮检查）。")
            _archive_kill(target, first_report, answer)   # 早退路径也接飞轮（十三杀实弹暴露的盲区）
            return
        if not first_report:
            first_report = report
        print(f"\n———— 调试第 {i + 1} 轮：失败报告喂给 Agent ————")
        print(report[-400:])
        # fail-test 方言引导（Day29：双星反斜杠验尸——指控是"期望抛错而没抛"的
        # 反向任务，Agent 3 轮×12 圈漫游找不到方向——护栏推不动方向未锁定的漫游。
        # 检测指控测试名特征，附方向提示：这不是"返回值错了"，是"该拒绝的没拒绝"。
        # TINYHARNESS_NO_FAILHINT：scratchpad A/B 实验开关——关掉引导复现漫游基线）
        hint = ""
        if not os.environ.get("TINYHARNESS_NO_FAILHINT") and re.search(
                r"(?:FAILED|SUBFAILED)\S*\s*\S*::(?:\w+::)?test_\w*(fail|invalid|error|reject|bad)\w*",
                report, re.I):
            hint = ("\n【方向提示】指控测试名暗示这是 fail-test 型：期望源码对**非法输入抛异常/报错**"
                    "（『应该拒绝而没拒绝』）。修法方向可能是加校验让它抛错，而不是修返回值。")
        messages.append({"role": "user", "content":
                         f"pytest 输出如下，请定位修复，并调用 run_tests 验证：\n\n{report[-2500:]}{hint}"
                         + (f"\n（当前诊断状态——已排除方向不许重复探索：\n{_hypotheses_view()}）"
                            if _HYPOTHESES else "")})
        policies = _round_policies(_guardrail_factory,
                                   _hypothesis_guardrail_factory,
                                   _draft_guardrail_factory,
                                   _knife_guardrail_factory)
        # 熔断恢复（第六杀验尸：12 圈密集烧完 QPS → 末圈三连败熔断 → 崩进程，
        # 压缩和后续轮全接锅——冷却该等不该崩，LLM 时间是唯一稀缺资源）
        import time as _time
        for attempt in range(2):
            try:
                answer = run_loop(messages, DEBUG_TOOLS, max_rounds=12,
                                  on_round=policies)
                break
            except RuntimeError as e:
                if "全通道熔断" not in str(e) or attempt:
                    raise
                print(f"———— 熔断冷却等待 310s（第 {i + 1} 轮满血重跑）————")
                _time.sleep(310)
        print(f"\n———— Agent 第 {i + 1} 轮总结：{answer[:200]} ————")
        # 轮间压缩（Day34 结构修）：第 1 轮探索结束 → 中段工具结果换成浓缩
        # 诊断结论，第 2/3 轮满血手术（四杀验尸：翻倍规律下第 3 轮只剩
        # 15k 生成额度）。原地替换——messages 切片赋值保引用
        if i == 0 and len(messages) > 6:
            before = len(messages)
            messages[:] = _compress_between_rounds(messages)
            print(f"———— 轮间压缩：{before} → {len(messages)} 条消息 "
                  f"（第 2/3 轮满血上下文）————")

    # 终审：外壳自己跑一次，不采信模型的自述
    final = run_pytest(target)
    if is_green(final):
        print("\n🎉 修好了：测试全绿。手术刀口（git diff）：")
        subprocess.run(["git", "diff"])
        _archive_kill(target, first_report, answer)   # 战果归档：红测试模式接飞轮
    else:
        print("\n😢 3 轮未修复。git diff 看它动过哪里，git checkout -- . 可一键回滚。")
        print(final[-400:])


def _archive_kill(target, first_report, answer):
    """战果归档（Day24：红测试模式接飞轮——十/十一/十二杀这类外来战果进病历库）。
    症状 = 指控书的 FAILED 行 + 提炼的异常名；涉及文件 = git diff 实际动过的源码。
    防污染门在 save_casecard 本体（所有归档路径一夫当关）。"""
    if not first_report or not answer:
        return
    lines = first_report.split("\n")
    # 兼容 pytest-subtests 方言（第4枪：矿机 extract_failed 修了，症状提取同族漏网
    # ——star run 第13杀的卡症状段是模板废话，18 个 SUBFAILED 全瞎）
    fail_lines = [l.strip()[:140] for l in lines
                  if l.strip().startswith(("FAILED", "SUBFAILED"))][:5]
    m = re.search(r"(\w+(?:Error|Exception|Interrupt))", first_report)
    exc_name = m.group(1) if m else "TestFailure"
    symptom = "\n".join(fail_lines + [f"{exc_name}: 指控书见 FAILED 行"]) or first_report[-300:]
    modified = subprocess.run(["git", "diff", "--name-only"],
                              capture_output=True, text=True).stdout.split()
    sources = [f for f in modified
               if not Path(f).name.lower().startswith("test")] or [target]
    card, status = save_casecard("、".join(sources), symptom, answer)
    if card:
        print(f"📋 战果归档（红测试模式接飞轮）：{card}（{status}）")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--bug":
        symptom_mode(" ".join(sys.argv[2:]))
    elif len(sys.argv) > 1 and sys.argv[1] == "--watch":
        watch_mode(sys.argv[2])
    else:
        main()
