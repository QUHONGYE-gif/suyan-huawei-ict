# 溯研 · 华为 ICT 宣传片 V3

[项目入口](../../README.md) · [比赛状态](../../docs/status.md) · [上一版制作记录](../ict-20261213-v2/README.md)

成片长 03:48.60，共 6,858 帧，1920 × 1080，30 fps。画面自带中文字幕，另附 52 条 SRT 字幕。本地 `output/` 内保存成片、字幕、局部画面预览和可编辑工程包。工程包包含 38 条分句配音、动画源码、配乐合成脚本、时间线及 Three.js 运行文件。

## 本版调整

- 为分子投影与去噪读数分配独立空间，流程连线停在刻度环外。中间结果在下方直接显现，避开步骤标题和工具名。
- 机柜指示灯向内对齐，最右侧灯心距槽位右边缘 14 像素。请求与返回动画在负载条外侧起止。
- 三张功能卡片就位后，只在相邻卡片之间绘制短连接线。标题和图标分层留白。
- 两个方法段落的副标题分别为“耗时估计”和“区间占优判据”。云端取回文件后直接进入片尾，片尾首行文字等架构图淡出后再出现。配乐和旁白按新时间线重新合成，全片较 V2 缩短 13 秒。

| 时间 | 内容 | 主要编辑位置 |
| --- | --- | --- |
| 00:00–00:55 | AI for Science 与团队协作困境 | stage.html、mol3d.js |
| 00:55–01:40 | 粒子聚合、溯研亮相、身份识别、采样参数变化 | stage.html |
| 01:40–01:59 | 溯研工作流引擎、逆向溯源、共享骨架 | stage.html 的 provenance |
| 01:59–02:18 | 任务规模和资源配置、贝叶斯线性回归、保形推断 | strategy.js 的 estimate |
| 02:18–02:35 | 复用与重算耗时区间，演示分离和重叠两种情形 | strategy.js 的 compare |
| 02:35–03:02 | 存储预算、边际重算代价、依赖更新和生成记录 | strategy.js 的 storage |
| 03:02–03:31 | 华为云五项服务协同 | cloud.js 的 cloud |
| 03:31–03:49 | 跨场景展望、品牌收尾 | stage.html 的 finale |

## 制作依据

- 根据《溯研——智能体驱动的AI4S工作流与数据溯源复用平台》申报书 3.2 节的耗时模型、区间判据、保留算法及比赛初稿的技术方案编排。只在候选产物符合条件后比较时间。读取、传输和校验的总耗时上界严格小于重算耗时下界时才优先复用。保留策略比较移除候选后增加的期望重算时间与释放空间之比，优先移出比值小的文件，按依赖更新估计。
- 回归散点、区间、容量条和候选结构均服务于方法讲解。华为云分工依据本地 ECS 工作台演示、模型问答及存储联测材料。更名仅涉及影片呈现。
- 原转场在 55.616 秒切换时对粒子坐标突加 1.6 弧度旋转并重置缩放。新动画从零旋转平滑加速，两幕沿同一散射轨迹衔接，文件在散射开始时渐隐，镜头在切点前回到同一倍率。
- 在比赛仓库 d1b84ef 工作区使用 `../ict-20261213/.venv/bin/python` 依次运行 `tts.py`、`score.py`。使用 `render.py` 的 `render_range` 三路渲染，帧区间左闭右开，分别为 [452,1597)、[1719,2205)、[3540,4870)、[6151,6858)。其余画面从 V2 无声母版按关键帧直接复制，保留 55.616 秒的粒子过渡。以 FFmpeg concat 拼接后运行 `finish.py`。完整重渲染可用下列命令，无需旧版母片。
- 《回声》加长版的段落、音符和语音避让由 score.py 控制，随机种子 20261213。回归示意散点使用固定种子 427。旁白为 zh-CN-YunxiNeural，语速 -4%。

## 本地制作

macOS arm64，Python 3.12.13，FFmpeg 8.1，Node 25.9，Three.js 0.149.0，Playwright 1.66.0 和 Chrome for Testing chromium-1234。字体 PingFang SC、Avenir Next、Menlo。需要 FFmpeg 与 FFprobe 在 PATH 中。以下命令在工程目录内运行，重新生成会替换本目录对应输出。修改前请使用新的工程副本。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
npm ci --prefix . --ignore-scripts
.venv/bin/python prep_structure.py
.venv/bin/python tts.py
.venv/bin/python render.py preview 22 25.4 30 46.8 55.6 55.633 67 129 147 210.4 211.3 212.4 226
.venv/bin/python render.py video --workers 4
.venv/bin/python score.py
.venv/bin/python finish.py
```

工程包已附带 Three.js 最小运行文件，可跳过 npm 安装。Chrome 路径由 render.py 的 CHROME 指定。调整文案时编辑 tts.py 中的 SCENES，并移走对应的旧分句 MP3，再运行 tts.py 联网合成缺失分句。captions.py 控制断句，timeline.json 同时驱动画面、音乐和字幕。改动时长后重新渲染和混音。单改音乐可只运行最后两条命令。
