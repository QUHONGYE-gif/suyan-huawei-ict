"""Write subtitles (.srt, same chunking as the burned-in captions) and mux the final MP4."""
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
TL = json.loads((HERE / "timeline.json").read_text())
OUT = HERE / "output"


def chunks():
    for line in TL["lines"]:
        text = re.sub(r"。$", "", line["text"])
        parts = line.get("captions", [text])
        parts = [p for p in parts if p]
        total = sum(len(p) for p in parts)
        t = line["start"]
        for p in parts:
            d = line["duration"] * len(p) / total
            yield re.sub(r"[，：；。]$", "", p), t, t + d
            t += d


def stamp(seconds):
    ms = int(round(seconds * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


OUT.mkdir(exist_ok=True)
items = list(chunks())
srt = ""
for i, (text, a, b) in enumerate(items):
    end = b
    srt += f"{i + 1}\n{stamp(a)} --> {stamp(end)}\n{text}\n\n"
(OUT / "溯研_华为ICT_技术加长版.srt").write_text(srt, encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(HERE / "build" / "video.mp4"), "-i", str(HERE / "build" / "mix.wav"),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest",
                "-movflags", "+faststart", str(OUT / "溯研_华为ICT_技术加长版.mp4")], check=True)
print(OUT / "溯研_华为ICT_技术加长版.mp4")
