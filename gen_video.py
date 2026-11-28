"""gen_video.py — B 站无口播版视频流水线：黑屏字幕卡 + 录屏变速剪辑 + 拼接
用法：.venv\\Scripts\\python gen_video.py  →  输出 docs/demo_final.mp4
"""
import subprocess
import sys
import tempfile
from pathlib import Path

FF = Path(sys.executable).parent.parent / "Lib/site-packages/imageio_ffmpeg/binaries"
FF = next(FF.glob("ffmpeg-win*.exe"))          # 静态 ffmpeg
RAW = "docs/raw_watch.mp4"
OUT = "docs/demo_final.mp4"
FONT = r"C\:/Windows/Fonts/msyh.ttc"           # 微软雅黑（drawtext 转义格式）
SIZE = "1486x1866"
FPS = "30"
BUILD = Path(tempfile.mkdtemp(prefix="tinyvideo_"))   # 跨环境正确的临时目录


def esc(p):
    """滤镜里 textfile 路径转义：冒号前加反斜杠"""
    return p.as_posix().replace(":", r"\:")

# ---------- 字幕卡： (文本, 时长秒, 颜色) ----------
CARDS = [
    ("我的 Agent 正在直播修 bug", 6, "white"),
    ("但今天真正讲的是：\n我如何证明自己的设计是错的", 6, "white"),
    ("修好的 bug 会存成「病例卡」", 5, "white"),
    ("下次遇到同类病，先翻病历再动脑\n——会复利的队医", 5, "white"),
    ("听起来很美对吧？\n我决定不信感觉，信数据：对照实验", 5, "white"),
    ("A 组：藏起病历（无记忆修复）", 5, "white"),
    ("无病历：16,939 tokens  ✅", 5, "white"),
    ("有病历：41,564 / 52,697 tokens", 5, "white"),
    ("贵了 3 倍。负优化。", 4, "red"),
    ("为什么？病历全文塞进上下文\n每一轮都在重发", 5, "white"),
    ("简单 bug 省下的推理费\n盖不住注入费", 5, "white"),
    ("教训：注入的信息\n价值密度必须高于它占的上下文", 5, "white"),
    ("敢用数据杀死自己的设计", 6, "white"),
    ("github.com/gzy-z/tiny-harness\n（实验数据全在 notes/）", 6, "#58a6ff"),
]


def run(*args):
    r = subprocess.run([str(FF)] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-500:])
        sys.exit(1)


def make_card(i, text, dur, color):
    tf = BUILD / f"card_{i:02d}.txt"
    tf.write_text(text, encoding="utf-8")
    out = str(BUILD / f"card_{i:02d}.mp4")
    run("-y", "-f", "lavfi", "-i", f"color=c=black:s={SIZE}:d={dur}:r={FPS}",
        "-vf", (f"drawtext=fontfile='{FONT}':textfile='{esc(tf)}'"
                f":fontcolor={color}:fontsize=58:line_spacing=24"
                f":x=(w-text_w)/2:y=(h-text_h)/2"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out)
    return out


def cut(src_raw, ss, to, speed, name):
    """切 [ss,to] 段并变速（speed=1 原速；1.5 即 1.5 倍速）"""
    out = str(BUILD / f"{name}.mp4")
    vf = "format=yuv420p" if speed == 1 else f"setpts=PTS/{speed},format=yuv420p"
    run("-y", "-ss", str(ss), "-to", str(to), "-i", src_raw,
        "-vf", vf, "-r", FPS, "-an", "-c:v", "libx264", out)
    return out


# ---------- 流水线 ----------
parts = []
parts.append(make_card(0, *CARDS[0]))
parts.append(make_card(1, *CARDS[1]))
parts.append(cut(RAW, 0, 12, 1, "segA"))        # 输入+心跳+崩溃（原速=戏眼）
parts.append(cut(RAW, 12, 50, 1.5, "segB"))     # 修复过程 1.5x
parts.append(cut(RAW, 50, 62, 2, "segC"))       # 二段监督 2x
parts.append(cut(RAW, 62, 67, 1, "segD"))       # ✅ 收官（原速）
for i, (t, d, c) in enumerate(CARDS[2:], start=2):
    parts.append(make_card(i, t, d, c))

lst = BUILD / "concat.txt"
lst.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
run("-y", "-f", "concat", "-safe", "0", "-i", str(lst),
    "-c", "copy", OUT)
print(f"✅ 成片：{OUT}")
