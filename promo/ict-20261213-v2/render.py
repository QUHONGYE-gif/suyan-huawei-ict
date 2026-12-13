"""Render stage.html frame by frame.

  python render.py preview 3.5 20 61.2      -> previews/t003.50.jpg ...
  python render.py video --workers 4        -> build/video.mp4 (silent)
"""
import argparse
import asyncio
import base64
import json
import subprocess
import time
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).parent
FPS = 30
CHROME = str(Path.home() / "Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
CHROME_ARGS = ["--use-angle=metal", "--enable-gpu-rasterization", "--ignore-gpu-blocklist"]


async def open_page(browser, timeline):
    page = await browser.new_page(viewport={"width": 1920, "height": 1080})
    page.on("console", lambda m: print("console:", m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: print("pageerror:", e))
    await page.goto((HERE / "stage.html").as_uri())
    await page.evaluate("tl => { window.TL = tl; }", timeline)
    await asyncio.wait_for(page.evaluate("window.ready"), 90)
    return page


async def frame_bytes(page, t, quality=0.94):
    url = await page.evaluate("([t, q]) => window.frameData(t, q)", [t, quality])
    return base64.b64decode(url.split(",", 1)[1])


async def preview(times):
    timeline = json.loads((HERE / "timeline.json").read_text())
    out = HERE / "previews"
    out.mkdir(exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, args=CHROME_ARGS)
        page = await open_page(browser, timeline)
        for t in times:
            path = out / f"t{t:06.2f}.jpg"
            path.write_bytes(await frame_bytes(page, t, 0.9))
            print(path)
        await browser.close()


async def render_range(browser, timeline, first, last, path):
    page = await open_page(browser, timeline)
    encoder = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg",
         "-i", "-", "-c:v", "libx264", "-preset", "fast", "-threads", "3", "-crf", "15", "-vf", "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709", "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709", "-pix_fmt", "yuv420p", str(path)],
        stdin=subprocess.PIPE)
    started = time.time()
    for frame in range(first, last):
        encoder.stdin.write(await frame_bytes(page, frame / FPS, 0.95))
        done = frame - first + 1
        if done % 150 == 0:
            print(f"{path.name}: {done}/{last - first} frames, {time.time() - started:.0f}s", flush=True)
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError(path)
    await page.close()


async def video(workers):
    timeline = json.loads((HERE / "timeline.json").read_text())
    total = int(round(timeline["total"] * FPS))
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    bounds = [round(total * k / workers) for k in range(workers + 1)]
    parts = [build / f"part{k}.mp4" for k in range(workers)]
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROME, args=CHROME_ARGS)
        await asyncio.gather(*[render_range(browser, timeline, bounds[k], bounds[k + 1], parts[k]) for k in range(workers)])
        await browser.close()
    listing = build / "parts.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(build / "video.mp4")], check=True)
    print("video:", build / "video.mp4", total, "frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["preview", "video"])
    parser.add_argument("times", nargs="*", type=float)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.mode == "preview":
        asyncio.run(preview(args.times))
    else:
        asyncio.run(video(args.workers))
