# Azure + Microsoft Fabric 实验套件（lab suite）

面向已经熟悉 AWS、Databricks、Glue、Athena 的数据工程师的实用实验路径。实验先用 AWS→Azure 的心智映射，然后聚焦 Microsoft 特有的控制平面、身份、OneLake、Fabric 工作负载、运维与部署实践。

## 实验规则（Lab rules）

- 把现有的 Fabric trial 作为学习环境。它有固定到期时间，且不由 Terraform 管理。
- 在了解清楚价格、区域、生命周期和 budget alert 之前，不要创建 Azure Fabric F-SKU capacity。可选的 paid-capacity 示例使用显式 opt-in，默认为 false。
- 用 Terraform 做可重复的 Azure/Fabric 平台配置；用 Git 加 Fabric CLI 或 `fabric-cicd` 管理 Fabric item 定义与晋级（promotion）。
- 遵循最小权限（least privilege）。从你登录的开发者身份开始；只在 CI/CD 实验时才创建 service principal 或 workload identity，并把权限限定在目标 workspace。
- 把 budget alert 当作告警，而不是花费上限。Azure budget 不会自动停止资源使用。
- 每个实验完成后，把 plan/输出、简短的架构说明和一条运维经验记录到 `notes/`。

## AWS→Microsoft 对照表

| AWS 经验 | Microsoft/Fabric 概念 | 要学的重要差异 |
|---|---|---|
| AWS account、Organizations、IAM | Entra tenant、Azure subscription、Azure RBAC | 租户身份、subscription 计费、Azure 资源权限和 Fabric 权限是相互独立的层。 |
| S3 data lake | ADLS Gen2 和 OneLake | OneLake 是 Fabric 的逻辑的、租户级数据湖；workspace 和 item 组织访问。 |
| Glue Data Catalog | Fabric workspace item 元数据、OneLake catalog、SQL endpoint 元数据 | 没有一一对应的 catalog 替代品；可发现性、治理和 SQL 元数据分散在不同的 Fabric 界面里。 |
| Glue ETL / Glue Jobs | Data Factory pipelines、Dataflow Gen2、Fabric notebooks/Spark jobs | 按作业特点选择编排、低代码转换还是代码优先的 Spark。 |
| Athena | Lakehouse SQL analytics endpoint 或 Fabric Warehouse | Lakehouse SQL endpoint 主要是 Delta 表之上的只读查询面；Warehouse 是单独编写的 T-SQL 数仓。 |
| Lake Formation grants | Entra group、workspace 角色、item 权限、OneLake 安全、SQL/semantic model 安全 | 这些控制会叠加；workspace 角色可能比单表授权更宽。练习找出实际生效的权限路径。 |
| CloudTrail / Cost Explorer | Azure Activity Log、Azure Cost Management、Fabric Capacity Metrics | Azure 计费和 Fabric capacity 消耗是相关但不同的视图。 |

## 路线（Route）

先做 Lab 0–3，理解身份、计费和 控制平面/数据平面 的边界。然后用当前 trial 的 `My workspace` 和 `FabricHandsOnLakehouse` 做 Lab 4–8。最后做 capstone 和 break/fix 演练。

当前浏览器环境已有 60 天 Fabric trial、绑定 trial capacity 的 `My workspace`，以及带样例表 `dbo.publicholidays` 的 `FabricHandsOnLakehouse`。免费的 trial 实验直接复用它。trial capacity 本身无法用 Microsoft Fabric Terraform provider 创建；不要因此推断所有 Fabric item 都必须手动在 portal 里创建。

## 完成标准（Done means）

学完整个套件后，你应该能够：

1. 解释哪些变更属于 Azure RBAC、Fabric workspace role、item 权限还是 tenant 设置。
2. 读懂 Terraform plan，在 apply 之前识别出成本、权限和破坏性变更。
3. 用可重复的方式创建 workspace 及其受支持的设置；能从 Git 部署 Fabric item 定义。
4. 搭建并排查一条增量 ingestion 路径，并在跨环境晋级时不硬编码 ID 或凭据。
5. 诊断 pipeline 失败、环境绑定错误、意外的 capacity 激增和过宽的权限。

## 官方起点（Official starting points）

- [微软端到端 Terraform + Fabric CI/CD 教程](https://learn.microsoft.com/en-us/fabric/cicd/tutorial-end-to-end-automation)
- [Fabric CI/CD 概览](https://learn.microsoft.com/en-us/fabric/cicd/cicd-overview)
- [Fabric CLI 本地部署教程](https://learn.microsoft.com/en-us/fabric/cicd/tutorial-fabric-cicd-local)
- [Microsoft Fabric Terraform provider](https://registry.terraform.io/providers/microsoft/fabric/latest/docs)
- [Azure Fabric capacity 的 Terraform 资源](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/fabric_capacity)
- [Fabric trial capacity 与到期行为](https://learn.microsoft.com/en-us/fabric/fundamentals/fabric-trial)
- [Fabric workspace 权限模型](https://learn.microsoft.com/en-us/fabric/security/permission-model)
- [Azure budget alerts](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/cost-mgt-alerts-monitor-usage-spending)