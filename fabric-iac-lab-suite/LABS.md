# 实验卡片（Lab cards）

每个实验都有一个具体成果和一道要诊断的问题。Lab 0 和 Lab 3–8 尽量使用 trial。需要开通付费 capacity 的实验标记为 **paid-capacity lab**，在了解清楚价格和花费之前必须保持 plan-only 模式。

## 0. 画出两个控制平面

**问题：** 为什么存在一个 Azure subscription，并不会自动让用户获得 Fabric workspace 的访问权？

- 画出 tenant → subscription/resource group → Fabric capacity → workspace → item → OneLake 数据 的图。
- 标出每一层各管什么：身份、计费、capacity、workspace 成员、数据访问。
- 对比 Azure role assignment 和 Fabric workspace role assignment。

**排障演练：** 一个用户能登录 Fabric 但无法创建 Lakehouse。在不授予宽泛管理员权限的前提下，找出缺失的层（capacity assignment、Fabric item 权限还是 tenant 设置）。

**交付物：** 一页纸的权限与计费边界图。

## 1. Entra 身份与最小权限

- 仅在需要时创建开发组（Entra group）和自动化身份。
- 在实验 workspace 里给开发组分配 Contributor 角色；workspace Admin 只保留给 workspace owner。
- 把 Azure subscription 角色和 Fabric workspace 角色分开审查。
- CI 场景下，如果 runner 和 provider 支持，优先用 workload identity federation/OIDC；否则把 client secret 放在受管的密钥库里、定期轮换，并且绝不提交到仓库。

**排障演练：** 一条 pipeline 调 Fabric REST API 收到 403。先检查 tenant 的 service principal 设置、该身份类型是否受 API 支持、workspace 角色、以及请求的具体 scope，然后才考虑改权限。

**交付物：** 身份矩阵：actor、scope、角色、用途、撤销路径。

## 2. 成本护栏与付费资源生命周期（**paid-capacity lab**）

- 检查当前 trial 状态，并把它与 Azure subscription 计费分开看。
- 在 Terraform 里为 resource group 和 Fabric capacity 生成 plan 但不 apply。付费 capacity 需要显式 opt-in 变量，固定 SKU 和区域，并审查 plan 里的 create/replace/destroy 操作。
- 配置 Azure budget 阈值和通知接收人。记录：budget 只会告警，不会停掉 Fabric capacity，也不保证硬性上限。
- 写一份付费 capacity 的暂停/恢复或删除的运维 runbook，并确认暂停或删除前所有 workspace 都有有效的目标。
- 用 Azure 定价计算器对比"按月开启"和"常开"两种方案的费用。

**排障演练：** 因为区域或 SKU 变了，Terraform 提议替换 capacity。在 apply 前停下；评估成本和工作负载影响，判断迁移（migration）是否比替换（replacement）更安全。

**交付物：** 审查过的 plan、budget alert 配置、capacity runbook、成本假设。

**护栏：** 可选的付费 capacity Terraform 示例中 `enable_paid_capacity = false`。Budget alert 不是计费停止开关。不要为了完成实验而 apply 付费 capacity 的 plan。

## 3. Workspace、capacity 与 trial 边界

- 复用现有的 trial `My workspace`；查看它的 workspace 类型和 trial 倒计时。
- 仅在有用时创建第二个 workspace，然后对比未绑定 capacity 的 Pro workspace 与 trial workspace 的行为差异。
- 记录哪些 workspace 设置可以由 Fabric provider 管理，哪些 trial/capacity 操作仍然只能在 portal/管理员端完成。
- 通过文档了解 trial 到期后会发生什么；不要取消或故意让当前 trial 过期。

**排障演练：** Lakehouse 创建被禁用。去追查 capacity assignment 和 workspace 类型，而不是反复重试创建 item。

**交付物：** workspace 清单，包含 capacity、owner、用途、到期时间/依赖。

## 4. OneLake、Lakehouse、Warehouse 与 SQL endpoint

- 浏览 `FabricHandsOnLakehouse` 及其 `dbo.publicholidays` Delta 表和 `Files` 区域。
- 打开 Lakehouse 的 SQL analytics endpoint，对比它与 Warehouse 的读取界面。
- 创建一个绑定到该 Lakehouse 的 notebook，用 Spark 读取样表；再写一条 SQL 查询打到 endpoint，对比结果。
- 记录哪些操作会写 Delta 数据，哪个界面主要用于 SQL 读取。

**排障演练：** 一张表在 Lakehouse Explorer 里可见，但 SQL 查询找不到它。检查表注册/Delta 格式、endpoint 的开通/同步、所选的 workspace/item、以及查询目标。

**交付物：** 一条 Spark 读取和一条 SQL 查询，返回相同的行数。

## 5. 可靠的 ingestion 与转换

- 搭一个小型批处理 pipeline：读取公开或生成的 CSV，写入 Bronze 文件，再产出 Silver 和 Gold Delta 表。
- 让写入幂等：重复运行同一份输入不应产生重复行。
- 加上 watermark/增量加载、schema 校验、坏记录的隔离（quarantine）路径、以及重试策略。
- 记录 run ID、输入行数、输出行数、被拒绝的行数。

**排障演练：** 把同一份文件投递两次，加一个可空列，再注入一个格式错误的日期。验证：无重复行、schema 演进受控、坏行被隔离。

**交付物：** 可重复运行的 pipeline/notebook，加一段简短的失败与恢复记录。

## 6. 安全与治理

- 把"分析师能看 Gold 但不能改源表"这个需求，映射到 workspace、item、OneLake、SQL 和 semantic model 的控制手段上。
- 用 Entra group 和最小权限的 workspace 角色；默认不要直接分享给个人。
- 用一个 Viewer 和一个 Contributor 身份对无害样表做访问测试。记录实际生效的权限和继承路径。
- 查看租户可用的 sensitivity label 和 Purview/OneLake catalog 概念；区分元数据治理和运行时数据授权。

**排障演练：** 一个用户看到了不该看的数据。先找最宽的继承授权，然后在最窄的受支持范围上收紧，再复测。

**交付物：** 访问矩阵，以及一个可复现的正向/负向访问测试。

## 7. Git、Terraform 与 CI/CD

- 控制平面定义放 Terraform，item 定义放 Git 仓库。
- Terraform 管稳定资源：workspace、设置、role assignment、Git 接线、以及受支持的连接。
- 用 Fabric Git integration 加 `fabric-cicd` 或 `fab deploy` 管理 notebook、lakehouse、pipeline、semantic model 和环境相关绑定。
- workspace/item ID 和 DEV/TEST 值都要参数化。密钥不要放在仓库文件里。
- 加 CI 步骤：格式化/校验、plan、静态策略检查、权限/成本变更走 PR 审查，然后 apply/deploy。
- 如果可行，把只读 plan 的凭据和 apply 的凭据分开；每个环境用窄权限身份。

**排障演练：** 一个晋级到 TEST 的 notebook 仍指向 DEV 的 Lakehouse。用环境参数修复绑定，重新运行部署。

**交付物：** 源码管理的 Dev → Test 部署，Git 里没有任何用户密钥，且第二次运行干净无变更。

## 8. 成本与性能运维

- 用 Fabric Capacity Metrics 和 Azure 成本视图，区分 CU 压力和 Azure 账单。
- 跑一个小型 Spark 作业，检查启动时间、利用率和 throttling 信号。
- 对比文件大小/分区方式，避免产出大量小文件；先测量再调优。
- 只在付费实验 capacity 上练习暂停/恢复；免费 trial 的生命周期不一样。

**排障演练：** 定时刷新和 Spark 作业撞在一起，用户报告 throttling。先关联 capacity metrics、作业时间点和 workload 优先级，再考虑扩容。

**交付物：** 一份简短的事故报告：时间线、证据、根因、以及一条低成本的改进措施。

## 9. 运维 break/fix 日

在一次性实验 workspace 里，一次只跑一个场景：

1. 撤销或过期一个测试用自动化凭据，然后在不扩权的前提下恢复它。
2. 改变源 schema，让 pipeline 在校验处停下，而不是悄悄污染 Gold。
3. 引入一批重复数据，证明幂等性。
4. 改一个 TEST 变量绑定，在晋级前抓住指向 DEV 的引用。
5. 移除一个用户的 Contributor 角色，验证其无法再写入。
6. 模拟一次意外成本告警，追溯到 Azure 资源、Fabric capacity 和 workload 证据。

不要通过取消租户 trial 或删除共享身份/capacity 来做测试。

## Capstone：从 Glue/Athena 到 Fabric 的运维模型

实现一个小型的每日分析工作流：

1. 把批处理源落到 OneLake Files。
2. 用 notebook 或 Dataflow Gen2 做 Bronze → Silver → Gold 转换，用 Data Factory pipeline 编排。
3. 通过 Lakehouse SQL endpoint 查询 Gold；只有在有用时才建小型 semantic model/报表。
4. 从 Git 把 item 定义部署 Dev → Test。
5. 把 Gold 配置为只读给分析者，限制源/工程 workspace 的写权限，并验证允许和拒绝两条路径。
6. 加上运行可观测性、任何付费 capacity 的 budget alert、以及一份简明的值班 runbook。

**完成测试：** 再跑一次不产生重复数据；Test 的 notebook 只指向 Test 资源；只读角色能查询到目标数据；写入者无法改动受保护的 Gold；Terraform plan 没有意外的成本或安全变更。