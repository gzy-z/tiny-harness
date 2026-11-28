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

# ---------- 字幕卡： (文本, 时长秒, 颜色) —— 长短句错落，信息密度优先 ----------
CARDS = [
    ("我的 Agent\n正在直播修 bug\n——没人教过它怎么修", 4, "white"),
    ("但今天真正想讲的\n不是它多能干\n而是我如何证明自己的设计是错的", 5, "white"),
    ("每次修好的 bug\n都会存成一张「病例卡」", 3.5, "white"),
    ("下次遇到同类病\n先翻病历，再动脑\n——我管这叫「会复利的队医」", 4, "white"),
    ("听起来很美，对吧？\n但我不信感觉\n我信数据：对照实验", 4, "white"),
    ("A 组：藏起病历\nB 组：亮出病历\n同一颗 bug", 4, "white"),
    ("无病历\n16,939 tokens ✅", 3.5, "white"),
    ("有病历\n41,564 / 52,697 tokens", 3.5, "white"),
    ("贵了 3 倍\n负优化", 3, "red"),
    ("病历全文塞进上下文\n每一轮，都在重发", 3.5, "white"),
    ("简单 bug 省下的推理费\n盖不住注入费", 3.5, "white"),
    ("教训：注入的信息\n价值密度必须高于\n它占用的上下文", 4, "white"),
    ("敢用数据\n杀死自己的设计", 4, "white"),
    ("github.com/gzy-z/tiny-harness\n实验数据全在 notes/", 5, "#58a6ff"),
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


def make_typing_card(tag, text, tail=2.2, cps=0.08):
    """打字机卡：文本逐字浮现（每 0.08s 多一个字），打完停 tail 秒。
    y 固定顶对齐——文字从固定起点长出来，不随行数重排跳动。"""
    parts = []
    for k in range(1, len(text) + 1):
        tf = BUILD / f"ty_{tag}_{k}.txt"
        tf.write_text(text[:k], encoding="utf-8")
        out = str(BUILD / f"ty_{tag}_{k}.mp4")
        run("-y", "-f", "lavfi", "-i", f"color=c=black:s={SIZE}:d={cps}:r={FPS}",
            "-vf", (f"drawtext=fontfile='{FONT}':textfile='{esc(tf)}'"
                    f":fontcolor=white:fontsize=44:line_spacing=20"
                    f":x=(w-text_w)/2:y=h*0.30"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", out)
        parts.append(out)
    # 尾停：完整文本定格
    tf = BUILD / f"ty_{tag}_end.txt"
    tf.write_text(text, encoding="utf-8")
    out = str(BUILD / f"ty_{tag}_end.mp4")
    run("-y", "-f", "lavfi", "-i", f"color=c=black:s={SIZE}:d={tail}:r={FPS}",
        "-vf", (f"drawtext=fontfile='{FONT}':textfile='{esc(tf)}'"
                f":fontcolor=white:fontsize=44:line_spacing=20"
                f":x=(w-text_w)/2:y=h*0.30"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out)
    parts.append(out)
    return parts


# ---------- 流水线（素材段全面 2x，只留收官原速——节奏紧凑） ----------
parts = []
parts.append(make_card(0, *CARDS[0]))
parts.append(make_card(1, *CARDS[1]))
parts.append(cut(RAW, 0, 62, 2, "segABC"))     # 输入+崩溃+修复+二段监督 全 2x
parts.append(cut(RAW, 62, 67, 1, "segD"))      # ✅ + 📊 收官（原速=呼吸感）
for i, (t, d, c) in enumerate(CARDS[2:6], start=2):   # 概念/实验设定 4 张散卡
    parts.append(make_card(i, t, d, c))

# ---------- 后半：两张打字机总结长卡 + 链接尾卡 ----------
parts += make_typing_card("A",
    "对照实验——\n"
    "无病历：16,939 tokens\n"
    "有病历：41,564 / 52,697\n"
    "贵了 3 倍，负优化")
parts += make_typing_card("B",
    "病历全文每轮重发，\n"
    "推理费盖不住注入费。\n"
    "注入的价值密度\n"
    "必须高于它占的上下文。\n"
    "敢用数据杀死自己的设计。")
parts.append(make_card(99, "github.com/gzy-z/tiny-harness\n实验数据全在 notes/", 5, "#58a6ff"))

lst = BUILD / "concat.txt"
lst.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
run("-y", "-f", "concat", "-safe", "0", "-i", str(lst),
    "-c", "copy", OUT)

# ---------- 混入 BGM（音量 0.25，结尾 4 秒淡出；make_bgm.py 生成） ----------
BGM = "docs/bgm.wav"
if Path(BGM).exists():
    final = str(BUILD / "final_music.mp4")
    run("-y", "-i", OUT, "-i", BGM,
        "-filter_complex",
        "[1:a]volume=0.25,afade=t=in:st=0:d=1.5,afade=t=out:st=76:d=4[bg]",
        "-map", "0:v", "-map", "[bg]", "-c:v", "copy", "-shortest", final)
    import shutil
    shutil.move(final, OUT)
    print("🎵 已混入 BGM（Am-F-C-G @ 90BPM）")
print(f"✅ 成片：{OUT}")
