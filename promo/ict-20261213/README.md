# 溯研 · 华为 ICT 宣传片

[比赛入口](../../README.md) · [比赛状态](../../docs/status.md)

本版由 2026 年 11 月原片的逐帧工程恢复。十幕共 5,388 帧，1920 × 1080，30 fps，时长 179.60 秒。成片与字幕在本地 `output/`，原始分句在 `voice/`。工程压缩包附带 29 段配音和 Three.js 运行文件，沿用现有配音可离线重渲染。

| 时间 | 内容 | 编辑入口 |
| --- | --- | --- |
| 00:00 – 00:31 | 诺贝尔化学奖、AI for Science、蛋白质设计三步 | stage.html、mol3d.js |
| 00:31 – 01:08 | 团队重复计算、来源丢失、溯研标志聚合 | stage.html |
| 01:08 – 01:40 | 结果身份、复用条件、参数变化与下游重算 | stage.html |
| 01:40 – 02:00 | AiiDA 溯源图与成员分支 | stage.html |
| 02:00 – 02:29 | 华为云架构、研究者确认、进度与归档 | cloud.js 中的 SCENES.cloud |
| 02:29 – 02:42 | 合成电表排名从前五改为前十，八次对照 | cloud.js 中的 SCENES.proof |
| 02:42 – 02:59.60 | 跨场景展望与片尾 | stage.html |

## 素材和口径

- 原片文件 SHA-256 为 `703b8424d68fd65e0ae0b4ed5c091c46bf8d18edd03db21a0ffaa4d51a1635b1`。从原片工程恢复舞台 v6、分子动画和配音脚本 v3、结构预处理及渲染与封装脚本 v2。沿用 [Top7 / 1QYS](https://www.rcsb.org/structure/1QYS) 公开坐标和 WebGL 动画。工作台场景为原片叙事示意。
- 比赛仓库参考版本 `d1b84ef`。架构依据为本地 `.local/ict/acceptance-7847b2d/delivery/` 中的工作台演示与 `.local/ict/evidence/` 中的 ECS 联测、MaaS 问答、Redis 缓存、RDS 索引和 OBS 归档校验。片中以动画串联各模块的职责，未将科研引擎全链条标为云上实测。
- 量化段仅采用[合成电表快照](../../web/demo/assets/meter-20261213.json)的 rerank 组。快照 SHA-256 为 `83ad5736429c714b5d854c3a2f5c8b8343c41b9636641896d0975192eb1f6907`。8 组 policy 均取回经校验的 OBS 汇总，无新增汇总事件，前十名次及摘要逐组与全量重算相同。工程包附该组对照的简表。未将这一结果外推到蛋白质计算。
- 原声《回声》由 score.py 以 48 kHz 合成，种子 20261213。发声体包括弓弦泛音、带非整数泛音的金属拨片、滤波噪声和短促敲击。tine 和 motif 控制音色与旋律，sections 控制各幕配器。语音使用原片的 zh-CN-YunxiNeural，语速 -4%。

## 本地制作

macOS arm64，Python 3.12.13，FFmpeg 8.1，Node 25.9，Three.js 0.149.0，Playwright 1.66.0 和 Chrome for Testing chromium-1234。字体 PingFang SC、Avenir Next、Menlo。需要 FFmpeg 与 FFprobe 在 PATH 中。以下命令在工程目录内运行，重新生成会替换本目录对应输出。修改前请使用新的工程副本。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
npm ci --prefix . --ignore-scripts
.venv/bin/python prep_structure.py
.venv/bin/python tts.py
.venv/bin/python render.py preview 6 97 142 160 177
.venv/bin/python render.py video --workers 4
.venv/bin/python score.py
.venv/bin/python finish.py
```

工程包已附带 Three.js 最小运行文件，可跳过 npm 安装。Chrome 路径由 render.py 的 CHROME 指定。调整文案时编辑 tts.py 中的 SCENES，并移走对应的旧分句 MP3，再运行 tts.py 联网合成缺失分句。captions.py 控制断句，timeline.json 同时驱动画面、音乐和字幕。改动时长后重新渲染和混音。单改音乐可只运行最后两条命令。
