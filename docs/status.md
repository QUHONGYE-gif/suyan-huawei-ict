# 华为 ICT 适配进度 · 2026-12-13

[返回比赛入口](../README.md) · [比赛适配清单](ict_checklist.md) · [独立私有仓库](https://github.com/QUHONGYE-gif/suyan-huawei-ict)

已在个人账户创建比赛仓库，开发分支为 `dev-qhy`。

## 比赛宣传片 · 2026-12-13

已在本地导出 [03:48.60 宣传片 V3](../promo/ict-20261213-v3/README.md)，保留 [04:01.60 技术加长版](../promo/ict-20261213-v2/README.md)和[三分钟版](../promo/ict-20261213/README.md)。V3 修复了骨架去噪、GPU 机柜和三张功能卡片的排版冲突，精简两处副标题。保留工作流引擎、贝叶斯回归、保形推断、存储策略和华为云协同架构，删去电表排名对照。已验证全片音视频可解码、时间戳连续、字幕时序及工程包完整性。

## 本地同步与验证 · 2026-12-12

- 从原仓库本地 Git 对象导出已核对的 [main 合并提交 e9ddf3f](https://github.com/QUHONGYE-gif/ai4s-workspace/commit/e9ddf3feaf297392eb070f761d950bb665afe153)，在本地核对业务、测试、资料与历史证据。保留比赛规则、已有本地修改及 PyMOL 1CRN 示例。未引入原 Git 历史、远端、开发技能或服务器专用 3011 转发。比赛仓库排除个人成员映射与原服务器配置，历史实验链接指向上游固定版本。新版工作台通过 AI4S_ENGINE_PORT 转发到本机独立引擎，默认端口 3003。
- macOS，Python 3.12.13，使用 `uv sync --frozen --python 3.12 --cache-dir .local/uv-cache` 安装比赛专用环境。执行 `for t in tests/*.cjs; do node "$t" || break; done`，六个脚本均通过。完整 pytest 收集时缺少 aiida，`.venv/bin/python -m pytest -q -rs tests --ignore=tests/test_reuse_decision.py` 得到 89 通过、22 跳过。日志和同步前备份在本地 `.local/sync.pmBvvP/`。
- 首次建仓从 Git 暂存区导出干净副本，在 macOS、Python 3.12.13 和 Node.js 25.9.0 下按[轻量回归命令](environment.md)核验。6 个前端脚本通过。首次 Python 检查受沙箱回环端口限制，允许本机监听后复验 89 通过、22 跳过，另排除依赖 AiiDA 的决策测试文件。导出目录为本地 `.local/ict-check.13ePgH/`。
- 真实引擎另需[指定内核](engine_service.md)及独立环境。本轮未执行模型推理、AiiDA 集成、真实大模型调用或云端验收。

## 12 月 12 日的比赛安排

按[适配清单](ict_checklist.md)先记录码道开发过程，并验证 MaaS 返回的结构化提案。

## 原项目历史记录（2026-11-14）

以下记录来自原项目，不能作为本比赛副本或华为云实测结果。

- `dev-qhy` 已整合 ckz、csr、wyh 最新交付，统一声明、候选 UUID、决策记录和内核。csr 与 qhy 两个真实成员容器的独立 profile 已通过归档传递、两阶段直接复用、单任务原生缓存、强制重算、新采样、不合格排除与换权重验证；完整矩阵及原生核对见 [R007](https://github.com/QUHONGYE-gif/ai4s-workspace/blob/e9ddf3feaf297392eb070f761d950bb665afe153/experiments/R007-member-reuse/record.md)，版本与接口见 [引擎说明](engine_service.md)。
- 任务注册中心支持版本化声明、逐项编辑、Agent 提案与确认、草稿恢复及导出；规则、发布流程和执行边界集中见 [任务声明](task_declarations.md)。
- [A 模块](aiida_tasks.md)提供真实 ProteinMPNN CalcJob、Parser、原生文件 Data 和产物清单；[C 模块](../README_C.md)支持编排、门禁、受控复用、有限重试与下游重筛选；[B 模块](../src/ai4s_query/README.md)只读查询原生状态、来源、文件、缓存和决策。
- [工作台](../web/README.md)覆盖工作流、实验、候选产物、模拟运行和来源查看；模拟快照按浏览器命名空间隔离并检查修订冲突。[Agent](agent_demo_run.md)支持资料提取、画布编辑、登记交接和实验配置，创建概述确认后再检查候选并启动模拟。
- [PyMOL](../tools/pymol_web/README.md)支持真实结构上传、显示切换和命令会话。[独立蛋白质设计程序](protein_pipeline.md)保留 RFdiffusion → ProteinMPNN → 可选 MMseqs2 → Boltz-2 的配置及执行入口。Docker + Coder 用于成员个人开发与预览。
- PR #11 精简了重复声明／决策文档、内核补丁副本、旧三策略验收入口和仅比对文案／副本的断言。业务源码、运行配置和既有实验 JSON 保持不变；历史源码链接保留在相应运行记录中。

### 原项目验证限制

- 工作台和实验 Agent 保留模拟流程，真实实验经显式入口转发到独立引擎。跨容器共享已验证 csr 与 qhy；其他成员组合、实验 Agent 页面闭环及真实成员鉴权尚未完成。
- 真实运行证据仅覆盖 ProteinMPNN 与简单筛选，未覆盖完整 RFdiffusion → ProteinMPNN → Boltz 链路，不构成性能或科研效果结论。A、C 的接口限制见各模块说明。
- R006／R007 使用真实 CPU ProteinMPNN；历史 GPU 证据见 [R005](https://github.com/QUHONGYE-gif/ai4s-workspace/blob/e9ddf3feaf297392eb070f761d950bb665afe153/experiments/R005-aiida-proteinmpnn/record.md)。本轮未新增 GPU 推理、真实模型中断恢复、真实 LLM 或浏览器验收。
- Agent 是单用户配置原型，新工作区需配置模型 API；自动 CI/CD 和正式产品部署尚未接入。
