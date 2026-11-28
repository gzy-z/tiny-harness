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

# ---------- 字幕卡： (文本, 时长秒, 颜色) —— 终端风：# 注释 / $ 命令行，GitHub Dark ----------
BG = "0x0d1117"          # GitHub Dark 底
GREEN, BLUE, WHITE = "0x7ee787", "0x58a6ff", "0xe6edf3"
CARDS = [
    ("# 我的 Agent 正在直播修 bug\n# 没人教过它怎么修", 4, GREEN),
    ("# 但今天想讲的\n# 是我如何证明自己的设计是错的", 5, GREEN),
    ("# 每次修好的 bug\n# 都会存成一张「病例卡」", 3.5, GREEN),
    ("# 下次同类病，先翻病历再动脑\n# ——会复利的队医", 4, GREEN),
    ("# 听起来很美，对吧？\n# 但我不信感觉，信数据：", 4, GREEN),
    ("$ ./run_experiment.sh --mode=A/B", 3.5, WHITE),
    ("# A 组：藏起病历\n# B 组：亮出病历\n# 同一颗 bug", 4, GREEN),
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
    run("-y", "-f", "lavfi", "-i", f"color=c={BG}:s={SIZE}:d={dur}:r={FPS}",
        "-vf", (f"drawtext=fontfile='{FONT}':textfile='{esc(tf)}'"
                f":fontcolor={color}:fontsize=48:line_spacing=22"
                f":x=w*0.10:y=h*0.32"),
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
    """终端风打字机卡：$ 提示符 + 逐字浮现 + █ 光标，打完停 tail 秒。
    固定左上锚点——不随行数重排。"""
    body = "$ " + text
    parts = []
    for k in range(1, len(body) + 1):
        tf = BUILD / f"ty_{tag}_{k}.txt"
        tf.write_text(body[:k] + "█", encoding="utf-8")   # 光标跟随打字点
        out = str(BUILD / f"ty_{tag}_{k}.mp4")
        run("-y", "-f", "lavfi", "-i", f"color=c={BG}:s={SIZE}:d={cps}:r={FPS}",
            "-vf", (f"drawtext=fontfile='{FONT}':textfile='{esc(tf)}'"
                    f":fontcolor={WHITE}:fontsize=44:line_spacing=20"
                    f":x=w*0.10:y=h*0.30"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", out)
        parts.append(out)
    tf = BUILD / f"ty_{tag}_end.txt"
    tf.write_text(body, encoding="utf-8")                  # 定格时光标消失
    out = str(BUILD / f"ty_{tag}_end.mp4")
    run("-y", "-f", "lavfi", "-i", f"color=c={BG}:s={SIZE}:d={tail}:r={FPS}",
        "-vf", (f"drawtext=fontfile='{FONT}':textfile='{esc(tf)}'"
                f":fontcolor={WHITE}:fontsize=44:line_spacing=20"
                f":x=w*0.10:y=h*0.30"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out)
    parts.append(out)
    return parts


# ---------- 流水线（素材段全面 2x，只留收官原速——节奏紧凑） ----------
parts = []
parts.append(make_card(0, *CARDS[0]))
parts.append(make_card(1, *CARDS[1]))
parts.append(cut(RAW, 0, 62, 2, "segABC"))     # 输入+崩溃+修复+二段监督 全 2x
parts.append(cut(RAW, 62, 67, 1, "segD"))      # ✅ + 📊 收官（原速=呼吸感）
for i, (t, d, c) in enumerate(CARDS[2:7], start=2):   # 概念/实验/分组 5 张
    parts.append(make_card(i, t, d, c))

# ---------- 后半：两张打字机总结长卡 + 互动钩 + 链接尾卡 ----------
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
parts.append(make_card(97, "# 你会怎么救这个病历库？\n# 评论区聊聊 →", 4, GREEN))
parts.append(make_card(99, "github.com/gzy-z/tiny-harness\n实验数据全在 notes/", 5, BLUE))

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
