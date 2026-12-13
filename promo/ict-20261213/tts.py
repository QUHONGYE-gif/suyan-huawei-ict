"""Generate narration clips with edge-tts and build timeline.json.

Each scene has a minimum length and a list of narration lines. A line may ask
to start no earlier than `at` seconds into its scene, so visual beats can be
synchronised with what the voice is saying.
"""
import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
import os
from captions import captions

VOICE = "zh-CN-YunxiNeural"
RATE = "-4%"
HERE = Path(__file__).parent
VOICE_DIR = HERE / "voice"
GAP_SECONDS = 0.28
TAIL_SECONDS = 1.2

# (scene id, minimum seconds, [(offset, text shown, text spoken)])
# The first line's offset is its start within the scene; later offsets are the
# pause after the previous line.
SCENES = [
    ("open", 14.0, [
        (2.6, "2024年，诺贝尔化学奖颁给了蛋白质设计与结构预测。", None),
        (0.6, "AI，正在改写科学研究的方式。", None),
    ]),
    ("pipeline", 17.0, [
        (0.8, "这就是 AI for Science。", None),
        (0.4, "设计一个全新的蛋白质，就像一条流水线：", None),
        (0.3, "AI 先画出骨架，再写出序列，最后预测它折叠成的样子。", None),
    ]),
    ("pain", 24.4, [
        (0.6, "一次计算，就可能占用显卡好几个小时。", None),
        (0.6, "当整个团队共用一台服务器，", None),
        (0.3, "你算过的结果，队友又算了一遍。", None),
        (0.7, "只改一个参数，也得从头再来吗？", None),
        (0.9, "几个月后，一份文件怎么来的，没人说得清。", None),
    ]),
    ("reveal", 12.4, [
        (1.6, "于是，我们做了溯研。", None),
        (0.8, "让每一份科学中间结果，都可判断、可复用、可追溯。", None),
    ]),
    ("identity", 15.0, [
        (0.8, "每份结果，都有一张由它的来历生成的身份证。", None),
        (3.2, "名字一样，来历可能不同。改了名，也能找到原件。", None),
    ]),
    ("reuse", 16.5, [
        (1.0, "想复现队友的结果？核对条件，接着用。", None),
        (2.6, "调了采样温度？骨架可以沿用，序列和结构重新计算。", None),
    ]),
    ("provenance", 20.0, [
        (0.8, "背后，是开源科学工作流引擎 AiiDA。", None),
        (0.6, "它像一只黑匣子，记下每一次计算的来龙去脉，", None),
        (0.2, "长成一棵可回溯的族谱。", None),
    ]),
    ("cloud", 23.0, [
        (0.4, "在华为云上，溯研工作台运行在弹性云服务器上。", None),
        (0.25, "想沿用旧结果，还是生成新样本？", None),
        (0.25, "智能体调用大模型，解释区别。你来做决定。", None),
        (0.3, "进度存入缓存，数据库记录索引，文件归档到对象存储。", None),
        (0.25, "凭这条索引，队友就能取回文件，核对内容。", None),
    ]),
    ("proof", 13.0, [
        (0.45, "以合成电表数据为例，把用电排名从前五改为前十。", None),
        (0.25, "八次对照，直接复用汇总，排名都和从头算的一致。", None),
    ]),
    ("finale", 17.0, [
        (0.8, "从蛋白质设计出发，走向更多科学场景。", None),
        (0.5, "让算力，花在新发现上，而不是重复劳动。", None),
        (1.0, "溯研，让科学结果被信任、被复用。", None),
    ]),
]


def audio_duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


async def synthesize(text: str, path: Path) -> None:
    if path.exists():
        return
    pending = path.with_suffix(".part")
    for attempt in range(4):
        try:
            voice = edge_tts.Communicate(text, VOICE, rate=RATE, proxy=os.environ.get("HTTPS_PROXY"), receive_timeout=25)
            await voice.save(str(pending))
            if audio_duration(pending) < 0.45:
                raise ValueError("truncated line")
            pending.replace(path)
            print(path.name, flush=True)
            return
        except Exception as exc:
            print(type(exc).__name__, str(exc)[:110], flush=True)
            if attempt == 3:
                raise
            await asyncio.sleep(2 + attempt)


async def main() -> None:
    VOICE_DIR.mkdir(exist_ok=True)
    timeline = {"voice": VOICE, "scenes": [], "lines": []}
    scene_start = 0.0
    for scene_id, minimum, lines in SCENES:
        cursor = 0.0
        scene_lines = []
        for index, (earliest, shown, spoken) in enumerate(lines):
            clip = VOICE_DIR / f"{scene_id}_{index}.mp3"
            await synthesize(spoken or shown, clip)
            duration = audio_duration(clip)
            start = earliest if index == 0 else cursor + max(earliest, GAP_SECONDS)
            scene_lines.append({"text": shown, "captions": captions(shown), "start": round(start, 3),
                                "duration": round(duration, 3), "clip": clip.name})
            cursor = start + duration
        length = max(minimum, cursor + TAIL_SECONDS)
        timeline["scenes"].append({"id": scene_id, "start": round(scene_start, 3),
                                   "duration": round(length, 3),
                                   "lines": [{"s": l["start"], "d": l["duration"]} for l in scene_lines]})
        for line in scene_lines:
            timeline["lines"].append({**line, "start": round(scene_start + line["start"], 3)})
        scene_start += length
    timeline["total"] = round(scene_start, 3)
    (HERE / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=1))
    print(f"total {scene_start:.1f}s")
    for scene in timeline["scenes"]:
        print(scene["id"], scene["start"], scene["duration"], scene["lines"])


if __name__ == "__main__":
    asyncio.run(main())
