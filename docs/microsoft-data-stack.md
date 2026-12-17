# 微软数据栈理解（Azure / Fabric）— AutoLab 知识库

本文是面向数据工程师的微软数据平台知识地图，锚定在 AWS/Databricks/Glue/Athena 经验上，并与 AutoLab 实验中的真实证据对应。

## 1. 全栈分层与控制边界

| 层 | 组件 | 管什么 | 不管什么 |
|---|---|---|---|
| 身份 | Microsoft Entra ID（tenant） | 用户、组、应用/服务主体、OIDC 联邦、MFA | 不管数据权限；不自动给 Fabric 访问权 |
| Azure 资源/计费 | Subscription、Resource Group、Azure RBAC | Azure 资源生命周期、费用、预算告警 | Azure role assignment 不会授予 Fabric workspace 访问权 |
| Fabric 容量 | Fabric Capacity / Trial Capacity (FTL) / PPU | CU 计算池、区域、暂停/恢复、SKU | 不决定谁能读表；容量绑定与工作区角色相互独立 |
| 工作区 | Fabric Workspace | 协作、workspace role（Admin/Member/Contributor/Viewer）、Git 集成 | 单个 item 的细粒度权限可进一步收窄或叠加 |
| 项目 | Lakehouse / Warehouse / Notebook / Pipeline / Semantic model / Report | 数据与计算产物 | 跨 workspace 共享需要显式授权/绑定 |
| 存储 | OneLake（租户级逻辑数据湖，底层 ADLS Gen2） | 统一命名空间、Delta 表、Shortcut、OneCopy | 不是"每个项目一个 S3 bucket"的心智模型 |
| 治理 | Purview、敏感性标签、OneLake catalog | 元数据、分类、血缘、合规标签 | 元数据治理 ≠ 运行时数据授权（Fabric/SQL/RLS 才在查询时强制执行） |

## 2. AWS → Microsoft 对照与"坑"

| AWS 经验 | Fabric / Azure 概念 | 重要差异（坑） |
|---|---|---|
| Account + IAM + S3 bucket per team | Entra tenant + subscription + OneLake 租户级逻辑湖 | 没有 per-team bucket 的天然隔离；隔离靠 workspace、item 权限、OneLake 安全与域 |
| Glue Data Catalog | Fabric item 元数据 + Lakehouse catalog + SQL endpoint | 可发现性/治理元数据分散；Delta 表注册与 SQL endpoint 同步需要确认 |
| Glue ETL / Jobs | Data Pipeline、Dataflow Gen2、Notebook(Spark) | 编排选择取决于 workload 与团队代码偏好；trial 容量并发限制会触发 430 |
| Athena（对 S3 外部表） | Lakehouse SQL analytics endpoint（Delta 只读查询面） | 不是独立数仓；写入走 Spark/Delta，SQL endpoint 主要只读 |
| Redshift / Synapse | Fabric Warehouse（独立 T-SQL 数仓） | 与 Lakehouse 的 Delta 数据不是同一份存储；不要混淆 SQL endpoint 与 Warehouse |
| CloudTrail / Cost Explorer | Azure Activity Log / Cost Management / Fabric Capacity Metrics | 计费视图（Azure）与 CU 消耗视图（Fabric）相关但不同；budget 只告警不停资源 |
| Lake Formation grants | Workspace roles + item permissions + OneLake 安全 + SQL/RLS/OLS | 多层叠加，最宽的继承授权生效；排障要逐层检查 |

## 3. Fabric 工作负载选型矩阵

| 场景 | 推荐 workload | 取舍 |
|---|---|---|
| 批处理 ingestion/转换，团队偏代码 | Notebook (Spark) + Data Pipeline 编排 | 灵活、生态好；trial 容量并发有限，需处理 430 与重试 |
| 低代码 / 公民集成 | Dataflow Gen2 / Copy job | 上手快；复杂逻辑和测试可维护性弱 |
| 增量流式/实时 | Eventstream + Eventhouse（KQL） | 实时分析强；与批处理 medallion 边界要设计清楚 |
| 大规模关系型数仓 / T-SQL | Fabric Warehouse | 独立存储、T-SQL 完整；与 Lakehouse Delta 双份数据需治理 |
| 语义层 / BI | Semantic model（Direct Lake / Import）+ Power BI Report | Direct Lake 直读 OneLake Delta；Import 需刷新调度；度量与 RLS 在语义模型定义 |
| 安全与治理 | Purview、敏感性标签、OneLake 安全、RLS/OLS | 区分元数据治理与运行时授权；RLS 在语义模型/SQL 层强制 |

## 4. 权限模型（四层 + 细粒度）

1. **Azure RBAC**：subscription/resource group 层面资源操作（如创建 Fabric capacity、配置 budget）；**不等于** Fabric 数据访问。
2. **Fabric Workspace Role**：Admin / Member / Contributor / Viewer，决定工作区内协作与管理能力。
3. **Item 权限与 OneLake 数据访问角色**：对单个 lakehouse/item/路径的表/文件级控制；Shortcut 会引入目标路径权限继承。
4. **SQL / 语义模型安全**：Lakehouse SQL endpoint 的 SQL 权限、Warehouse 对象权限、语义模型的 RLS（行级）与 OLS（对象级）。查询时按最宽有效授权生效；需要正向/负向身份测试。
5. **Purview / 敏感性标签**：元数据分类、血缘与合规标签，本身不是查询期授权执行点（但可与策略集成）。

## 5. 容量、CU 与排障（来自 AutoLab 实测）

- **CU（Capacity Unit）**：Fabric 容量的共享弹性计算池；不是每个作业独占集群。trial FTL4 是受限的共享池。
- **throttling / 430**：实测在 Data Pipeline 连续触发 Bronze → Silver 时，Silver 拿到 `TooManyRequestsForCapacity` (HTTP 430)：
  `This Spark job can't be run because you've hit spark overall capacity compute limit`。
  说明前一个 Notebook 的 Spark 会话尚未释放时，下一个作业可能被限流。
- **恢复策略**：为 pipeline 活动配置 `retry`（本仓库设置为 retry=2 / interval 90s）；或错峰运行 Notebook；不要用更多并发硬撞容量。
- **Capacity Metrics**：Fabric 侧看 CU 消耗/限流；Azure Cost Management 看计费；trial 名称带创建时间戳可用于推算到期日（AutoLab 观察到 `Trial-20261206T005132Z-...`，FTL4，Australia East，state Active）。
- **成本护栏**：Azure budget 只是告警，不会自动停资源；真正停止成本需要暂停/删除 capacity（或在 trial 到期时接受回收）。`labctl report cost` 生成两份报告（JSON + Markdown）并在 GitHub Actions 每周定时提交。

## 6. Terraform / Git / Portal 的分工

| 层面 | 工具 | 本仓库现状 |
|---|---|---|
| Azure 基础设施（capacity、resource group、budget） | Terraform（`azure` 模块文件在 `fabric-iac-lab-suite/terraform/`） | `enable_paid_capacity = false` 默认护栏；trial capacity 不由 Terraform 管理；本次未创建任何付费容量 |
| Fabric item 定义（notebook / pipeline / 语义模型） | Git 中的声明式定义 + `labctl` / `fabric-cicd` | `fabric/autolab/notebooks/`、`fabric/autolab/config/`；部署参数按名字，不硬编码 GUID |
| CI/CD 与 OIDC | GitHub Actions + Azure OIDC 联邦凭据 | `AutoLab-CI` app，无客户端密钥，仅有 federated credentials；SP 仅在 AutoLab / AutoLab_TEST 有 Contributor |
| 只能在 Portal 做的操作 | trial 管理、部分租户设置、交互式 UI 排障 | 本次只读检查并记录，不做超范围修改 |

## 7. Medallion 建模与幂等（AutoLab 实测设计）

- **Bronze**：CSV 原样入 `bronze_orders`，加 `_ingest_ts` / `_run_id` / `_source_file`；`bronze_file_ledger` 记录已处理文件名，重投同文件会被跳过（文件级幂等）。
- **Silver**：按 `etl_watermark` 增量读取 Bronze；校验 `order_id`、`order_ts`、`quantity`；坏行写入 `silver_orders_quarantine` 并统计原因；好行先按 `order_id` 取最新 ingest 去重，再 `DeltaTable.merge` upsert 到 `silver_orders`（行级幂等），拒绝率门禁 10%。
- **Gold**：从 Silver 全量重建 `gold_orders_daily`（按日/区域/门店聚合，overwrite 幂等），并记录 `etl_run_log`。
- **AutoLab 实测**：源文件 9 个、 Bronze 2700 行、Silver 去重后 1500 行、quarantine 17 行、Gold 180 行（期望值由 `checks` 中的 CSV 确定性计算）。
