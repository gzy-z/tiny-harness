"""enrich_baseline.py — 任务清单基线富集（一次性，第二道护栏的判定层配套）

对九任务原始快照跑全量测试，把装弹态的红集写进 task.json 的 baseline_full。
全量终审的判据 = 猎杀后全量红集 ⊆ baseline_full（指控转绿 + 零误伤）。

跑法：.venv\\Scripts\\python bench\\enrich_baseline.py
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))
from prey_batch import extract_failed  # noqa: E402
BENCH = ROOT / "bench"
PY = sys.executable


def main():
    for tj in sorted((BENCH / "tasks").glob("*/task.json")):
        manifest = json.loads(tj.read_text(encoding="utf-8"))
        repo = tj.parent / "repo"
        from prey_batch import _task_env
        env = _task_env(repo, bytecode_lock=True)     # src 布局注入（Day29 同族补漏）
        # python_files 放宽到 test*.py：slugify 老脉的指控书叫 test.py（无下划线），
        # pytest 默认收集规则不认——显式传文件能跑，全量口径一开就漏收（基线富集当场抓的雷）
        r = subprocess.run([PY, "-m", "pytest", "-q", "-o", "addopts=",
                            "-o", "python_files=test*.py", "-p", "no:cacheprovider"],
                           cwd=repo, text=True, capture_output=True, env=env)
        out = r.stdout or ""
        failed = extract_failed(out)
        if "unrecognized arguments" in out or "error during collection" in out:
            print(f"⛔ {tj.parent.name}：全量基线跑不动（引擎红）——跳过，不写基线")
            continue
        baseline = failed
        # 一致性自检：指控集必须 ⊆ 全量基线（指控不红 = 任务坏，verify 也过不了）
        leaked = set(manifest["accusations"]) - set(baseline)
        if leaked:
            print(f"⚠ {tj.parent.name}：指控 {len(leaked)} 条不在全量基线里（口径漂移）——照实记录")
        manifest["baseline_full"] = baseline
        tj.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        n = len(re.findall(r"(\d+) passed", out))
        print(f"✓ {tj.parent.name}：全量基线 {len(baseline)} 红 · {out.strip().splitlines()[-1]}")


if __name__ == "__main__":
    main()
