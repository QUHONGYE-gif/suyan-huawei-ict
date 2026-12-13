# 溯研 · 华为 ICT 创新赛

溯研帮助研究人员追溯 AI4S 实验产物，判断哪些步骤可以复用、哪些需要重新计算。首个场景是蛋白质设计。现有工作台提供模拟流程和单独的真实实验入口，两者的验证范围见[当前状态](docs/status.md)。

**开发入口**　[华为 ICT 适配清单](docs/ict_checklist.md) · [云控制台截图](docs/ict-console-20261213/README.md) · [本地环境](docs/environment.md) · [仓库与协作](docs/collaboration.md) · [部署边界](docs/operations.md)

## 本地预览

在仓库根目录使用 Python 3.12。以下命令仅启动工作台，浏览器访问 [本机 3000 端口](http://127.0.0.1:3000/)。

```bash
python3 scripts/serve_workbench.py --host 127.0.0.1 --port 3000 --data-dir .local/ict/workbench
```

此命令不会启动模型、Agent、PyMOL 或 AiiDA。旧页面仍使用「研序」名称。独立引擎与模拟工作台必须分开验收。

进入工作台侧栏的「复用实测」，或直接打开[本机复用实测页](http://127.0.0.1:3000/workbench.html#/benchmark)。该页只读展示[合成电表的 ECS 实测快照](web/demo/assets/meter-20261213.json)，可逐组核对耗时、汇总次数、排名与文件摘要。浏览器校验快照完整性，查看数据无需云凭据，也不会提交计算。

[服务核验页](http://127.0.0.1:3000/cloud-check.html)分别显示当前站点的工作台、Agent、云模式检查结果和带日期的比赛联测快照。单独启动本地工作台时，Agent 和云模式可能未启用。[检查代码](web/demo/cloud-check.js)只访问同源只读接口，[测试](tests/test_cloud_check.cjs)覆盖异常响应与单项失败。

## 代码与说明

| 入口 | 主要内容 |
| --- | --- |
| [工作台](web/README.md) · [页面](web/demo/) · [HTTP 服务](src/workbench/) | 实验、工作流、模拟快照和真实实验代理 |
| [合成电表复用对照](scripts/benchmark_meter_reuse.py) · [测试](tests/test_meter_reuse.py) | 独立的 ECS 数据汇总与排名对照，使用工作台云存储适配器，不调用科研引擎。运行 `python scripts/benchmark_meter_reuse.py --help` 查看选项。已配置比赛云服务时，`--read UUID` 读取已有汇总，`--publish 新UUID` 会写入隔离索引、短期进度和一个保留的 OBS 对象 |
| [Agent](docs/agent_demo_run.md) · [任务声明](docs/task_declarations.md) | 结构化配置、编辑确认与声明版本 |
| [真实引擎](docs/engine_service.md) · [任务](docs/aiida_tasks.md) · [工作流](README_C.md) | 独立 AiiDA 环境、执行与复用决策 |
| [只读查询](src/ai4s_query/README.md) · [PyMOL](tools/pymol_web/README.md) | 来源回查与结构展示 |
| [独立程序](docs/protein_pipeline.md) · [测试](tests/) | 运行要求及检查入口 |
| [华为 ICT 宣传片 V3](promo/ict-20261213-v3/README.md) · [技术加长版](promo/ict-20261213-v2/README.md) · [三分钟版](promo/ict-20261213/README.md) | 各版动画源码、时间线、配音与配乐脚本及制作说明。成片、音轨和工程压缩包单独保存在本地 |
| [用户原文](docs/vision.md) · [设计草案](docs/research_plan.md) · [实施计划](docs/implementation_plan.md) | 原项目研究背景及分阶段设想 |

## 来源与范围

本仓库从 [AI4S 工作台 e9ddf3f](https://github.com/QUHONGYE-gif/ai4s-workspace/tree/e9ddf3feaf297392eb070f761d950bb665afe153) 及比赛本地修改独立起步，保留原团队的[模块贡献记录](docs/engine_service.md#契约与代码来源)和 PyMOL 1CRN 示例。原项目 Git 历史、部署资源与个人配置不随代码迁入。定制内核仍由[单独源码仓库](https://github.com/QUHONGYE-gif/aiida-core/tree/ai4s-2.9.4-2)维护。
