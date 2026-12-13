# 溯研 · 华为云控制台截图

[返回比赛适配清单](../ict_checklist.md)

2026 年 12 月 13 日。时间取自原图文件名，表示留图时间。账号、地址、资源标识等已用实色遮挡，PNG 元数据已移除，尺寸与遮挡范围外的像素保持不变。

| 画面 | 留图时间 | 可核对的信息 |
| --- | --- | --- |
| [DCS 双实例监控](redis-monitor.png) | 18:05:38 | 监控页同时列出 suyan-ict-redis 和 suyan-ict-t2-redis。画面展示两个实例的监控采样，不能据此归因到某一次工作台请求。 |
| [DCS 双实例列表](redis-list.png) | 18:05:51 | 两行均为运行中的 Redis 7.0 单机实例，容量各 0.125 GB。此页的名称被控制台截断，完整名称见监控页。 |
| [ECS 运行与配置](ecs.png) | 12:25:51 | suyan-ict-ecs 位于西南-贵阳一，使用 Ubuntu 24.04、2 vCPU、4 GiB 内存和 40 GiB 系统盘。 |
| [RDS PostgreSQL 实例](rds.png) | 12:25:37 | suyan-ict-pg 为 PostgreSQL 16 单机实例，1 vCPU、2 GB 内存、40 GB SSD 云盘。 |
| [原 Redis 实例](redis-main.png) | 12:44:37 | suyan-ict-redis 使用密码访问，公网关闭。临时实例只供 T2 验收，工作台仍使用原实例。 |
| [OBS 私有桶列表](obs-bucket.png) | 12:58:19 | 截图时桶列表显示私有桶、0 个对象、0 Byte。后续对象写入与校验另见实测记录，不能从这张图判断桶内已有文件。 |
| [MaaS 当日调用统计](maas.png) | 18:16:19 | DeepSeek-V4.1-Flash-1017 在截图所选当日范围内累计 12 次调用、0 次失败，共 42,156 tokens。统计包括所选范围内的全部调用，不将其全部归给单次验收。 |

## DCS 双实例

![DCS 监控中的原实例和 T2 临时实例](redis-monitor.png)

![两台 Redis 7.0 的运行状态和规格](redis-list.png)

## 计算与存储

![ECS 运行与配置](ecs.png)

![RDS PostgreSQL 详情](rds.png)

![原 Redis 实例详情](redis-main.png)

![OBS 建桶阶段](obs-bucket.png)

## 模型调用

![MaaS 调用统计](maas.png)
