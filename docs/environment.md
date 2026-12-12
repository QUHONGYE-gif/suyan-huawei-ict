# 比赛开发环境

[返回入口](../README.md) · [适配清单](ict_checklist.md) · [验证记录](status.md)

本机开发使用 Python 3.12、uv、Node.js。工作台只需标准库。以下命令在仓库根目录安装锁定依赖并执行轻量回归。

```bash
uv sync --frozen --python 3.12 --cache-dir .local/uv-cache
for t in tests/*.cjs; do node "$t" || exit 1; done
.venv/bin/python -m pytest -q -rs tests --ignore=tests/test_reuse_decision.py
```

轻量回归排除依赖 AiiDA 的决策测试，其他集成用例也可能跳过。完整检查需要[独立内核和 profile](engine_service.md#独立安装与启动)，使用独立数据目录及专用端口。工作台在回环地址通过 `AI4S_ENGINE_PORT` 连接引擎，默认 3003。启动前确认端口和服务归属。

[Agent](agent_demo_run.md) 和 [PyMOL](../tools/pymol_web/README.md) 的联合启动说明源自原 Linux 开发环境。当前 macOS 轻量环境不包含这些系统级依赖。示例配置中的路径需换成比赛专用目录。禁止使用原团队的凭据、数据库或工作目录。
