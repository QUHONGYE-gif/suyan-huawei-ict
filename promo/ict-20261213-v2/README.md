# 溯研 · 华为 ICT 技术加长版

[项目入口](../../README.md) · [比赛状态](../../docs/status.md) · [上一版制作记录](../ict-20261213/README.md)

成片长 04:01.60，共 7,248 帧，1920 × 1080，30 fps。画面自带中文字幕，另附 SRT。影片、字幕、短片和可编辑工程包在本地 `output/`。工程包包含 40 条分句配音、可编辑的动画和音乐、时间线及 Three.js 运行文件。

| 时间 | 内容 | 主要编辑位置 |
| --- | --- | --- |
| 00:00–00:55 | AI for Science 与团队协作困境 | stage.html、mol3d.js |
| 00:55–01:40 | 粒子聚合、溯研亮相、身份识别、采样参数变化 | stage.html |
| 01:40–01:59 | 溯研工作流引擎、逆向溯源、共享骨架 | stage.html 的 provenance |
| 01:59–02:18 | 任务规模和资源配置、贝叶斯线性回归、保形推断 | strategy.js 的 estimate |
| 02:18–02:35 | 复用与重算耗时区间，演示分离和重叠两种情形 | strategy.js 的 compare |
| 02:35–03:02 | 存储预算、边际重算代价、依赖更新和生成记录 | strategy.js 的 storage |
| 03:02–03:31 | 华为云五项服务协同 | cloud.js 的 cloud |
| 03:31–03:44 | 合成电表前十名对照 | cloud.js 的 proof |
| 03:44–04:02 | 跨场景展望、品牌收尾 | stage.html 的 finale |

## 制作依据

- 根据《溯研——智能体驱动的AI4S工作流与数据溯源复用平台》申报书 3.2 节的耗时模型、区间判据、保留算法及比赛初稿的技术方案编排。只在候选产物符合条件后比较时间。读取、传输和校验的总耗时上界严格小于重算耗时下界时才优先复用。保留策略比较移除候选后增加的期望重算时间与释放空间之比，优先移出比值小的文件，按依赖更新估计。
- 回归散点、区间、容量条和候选结构均服务于方法讲解。实测段沿用[电表快照](../../web/demo/assets/meter-20261213.json)中 rerank 的 8 组对照，见 rerank.csv。华为云分工依据本地 ECS 工作台演示、模型问答及存储联测材料。更名仅涉及影片呈现。
- 原转场在 55.616 秒切换时对粒子坐标突加 1.6 弧度旋转并重置缩放。新动画从零旋转平滑加速，两幕沿同一散射轨迹衔接，文件在散射开始时渐隐，镜头在切点前回到同一倍率。
- 本地制作于比赛仓库 d1b84ef 工作区。用上一版的专用 Python 环境执行 tts.py、score.py、finish.py。未改镜头直接取自上版无声母版。新增和重制段通过 render.py 的 render_range 分段生成，帧范围为左闭右开 [1597,1956) 与 [2944,5554)。以 FFmpeg concat 直接拼接，新增时长 62 秒。完整重渲染可用下列命令，无需旧版母片。
- 《回声》加长版的段落、音符和语音避让由 score.py 控制，随机种子 20261213。回归示意散点使用固定种子 427。旁白为 zh-CN-YunxiNeural，语速 -4%。

## 本地制作

macOS arm64，Python 3.12.13，FFmpeg 8.1，Node 25.9，Three.js 0.149.0，Playwright 1.66.0 和 Chrome for Testing chromium-1234。字体 PingFang SC、Avenir Next、Menlo。需要 FFmpeg 与 FFprobe 在 PATH 中。以下命令在工程目录内运行，重新生成会替换本目录对应输出。修改前请使用新的工程副本。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
npm ci --prefix . --ignore-scripts
.venv/bin/python prep_structure.py
.venv/bin/python tts.py
.venv/bin/python render.py preview 55.6 55.633 104 136 147 152 169 175 179 205 222
.venv/bin/python render.py video --workers 4
.venv/bin/python score.py
.venv/bin/python finish.py
```

工程包已附带 Three.js 最小运行文件，可跳过 npm 安装。Chrome 路径由 render.py 的 CHROME 指定。调整文案时编辑 tts.py 中的 SCENES，并移走对应的旧分句 MP3，再运行 tts.py 联网合成缺失分句。captions.py 控制断句，timeline.json 同时驱动画面、音乐和字幕。改动时长后重新渲染和混音。单改音乐可只运行最后两条命令。
