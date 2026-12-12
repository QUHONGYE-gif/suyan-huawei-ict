# 溯研 · 华为 ICT 创新赛

溯研帮助研究人员追溯 AI4S 实验产物，判断哪些步骤可以复用、哪些需要重新计算。首个场景是蛋白质设计。现有工作台提供模拟流程和单独的真实实验入口，两者的验证范围见[当前状态](docs/status.md)。

**开发入口**　[华为 ICT 适配清单](docs/ict_checklist.md) · [本地环境](docs/environment.md) · [仓库与协作](docs/collaboration.md) · [部署边界](docs/operations.md)

## 本地预览

在仓库根目录使用 Python 3.12。以下命令仅启动工作台，浏览器访问 [本机 3000 端口](http://127.0.0.1:3000/)。

```bash
python3 scripts/serve_workbench.py --host 127.0.0.1 --port 3000 --data-dir .local/ict/workbench
```

此命令不会启动模型、Agent、PyMOL 或 AiiDA。旧页面仍使用「研序」名称。独立引擎与模拟工作台必须分开验收。

## 代码与说明

| 入口 | 主要内容 |
| --- | --- |
| [工作台](web/README.md) · [页面](web/demo/) · [HTTP 服务](src/workbench/) | 实验、工作流、模拟快照和真实实验代理 |
| [Agent](docs/agent_demo_run.md) · [任务声明](docs/task_declarations.md) | 结构化配置、编辑确认与声明版本 |
| [真实引擎](docs/engine_service.md) · [任务](docs/aiida_tasks.md) · [工作流](README_C.md) | 独立 AiiDA 环境、执行与复用决策 |
| [只读查询](src/ai4s_query/README.md) · [PyMOL](tools/pymol_web/README.md) | 来源回查与结构展示 |
| [独立程序](docs/protein_pipeline.md) · [测试](tests/) | 运行要求及检查入口 |
| [用户原文](docs/vision.md) · [设计草案](docs/research_plan.md) · [实施计划](docs/implementation_plan.md) | 原项目研究背景及分阶段设想 |

## 来源与范围

本仓库从 [AI4S 工作台 e9ddf3f](https://github.com/QUHONGYE-gif/ai4s-workspace/tree/e9ddf3feaf297392eb070f761d950bb665afe153) 及比赛本地修改独立起步，保留原团队的[模块贡献记录](docs/engine_service.md#契约与代码来源)和 PyMOL 1CRN 示例。原项目 Git 历史、部署资源与个人配置不随代码迁入。定制内核仍由[单独源码仓库](https://github.com/QUHONGYE-gif/aiida-core/tree/ai4s-2.9.4-2)维护。
