# 面试准备计划：Azure Fabric 数据工程

目标：完成整个实验套件，让你能自信地回答 Fabric/数据工程面试问题，以你的 AWS/Databricks/Glue/Athena 背景为锚点。

工作假设：你的 60 天 Fabric trial 仍然有效。**先确认 trial 到期日**，并安排实验顺序，让付费 capacity 和 CI/CD 的工作在 trial 有效期内完成。

## 如何使用本计划

- 每个阶段 = `LABS.md` 里的实验 + 一节"面试视角"。
- 每个实验结束后，把交付物写进 `notes/`（README 的要求），并往 `notes/interview-qa.md` 里加 2–3 条要点式答案——像给面试官讲解一样把答案说出来，再对照文档核实。
- 经验法则：当你能*不看提示诊断出排障演练的问题*、并且能*解释交付物的设计选择*时，这个实验才算完成。

---

## 阶段 0 —— 准备（半天）

1. 验证工具：`az` CLI 已登录（`az login --allow-no-subscriptions`）、Terraform >= 1.11、能访问 Fabric portal。
2. 确认 trial：workspace `My workspace` 绑定在 trial capacity 上，记下到期日。
3. 只读运行 Terraform starter：
   - `cp terraform/terraform.tfvars.example terraform/terraform.tfvars`
   - 在 `terraform/` 里执行 `terraform init && terraform plan` —— 期望看到 "no changes"，或一个不涉及任何计费资源的 plan。
4. （可选）按 `terraform/README.md` 用 `terraform import` 导入现有 Lakehouse，然后重跑 `plan`，逐行读懂每一行的含义。
5. 创建 `notes/` 和 `notes/interview-qa.md`。

**检查点：** 你能解释 Fabric Terraform provider 能管什么、不能管什么（它管不了 trial capacity；item 定义属于 Git）。

## 阶段 1 —— 控制平面、身份、成本（Lab 0–3，约 2–3 天）

这是面试中第一区分点：大多数候选人熟悉 Fabric item，很少有人能讲清权限/计费边界。

- **Lab 0** —— 凭记忆画出 tenant → subscription → capacity → workspace → item → OneLake 的图，再对照验证。演练："能登录但建不了 Lakehouse"的排查。
- **Lab 1** —— Entra group + role assignment；建立身份矩阵（actor / scope / 角色 / 用途 / 撤销）。演练：Fabric REST API 403 的排查顺序。
- **Lab 2（只看 plan！）** —— 审查付费 capacity 的 plan 但不 apply。配置 budget alert；写暂停/恢复/删除的 runbook。在 Azure 定价计算器里对比按月开启与常开的价格。
- **Lab 3** —— workspace 清单：capacity 绑定、owner、到期依赖。

**面试视角 —— 要能回答：**
- Entra ID、Azure subscription、Fabric tenant 有什么区别？每一层身份分别在哪里？
- Azure RBAC、Fabric workspace role、item 权限、tenant 设置 —— 各管什么？（对应 README "完成标准" 第 1 条。）
- 为什么 Azure role assignment 不会给你 Fabric 访问权？
- Azure budget alert 能阻止花费吗？（不能——它只通知。要知道硬上限的替代方案：quota、policy、暂停 capacity。）
- Service principal 与 workload identity federation（OIDC）—— 为什么 CI 首选 OIDC？

## 阶段 2 —— 数据平台核心（Lab 4–5，约 3–4 天）

- **Lab 4** —— Lakehouse vs Warehouse vs SQL analytics endpoint。做 Spark 读取和行数一致的 SQL 查询。
- **Lab 5** —— medallion pipeline：CSV 落地 → Bronze 文件 → Silver/Gold Delta。不可妥协项：幂等重跑、watermark/增量加载、schema 校验、隔离路径、运行可观测性（run ID、输入/输出/拒绝行数）。然后跑失败演练（重复文件、可空列、坏日期）。

**面试视角 —— 要能回答：**
- OneLake 和 ADLS Gen2 是什么关系？（租户级单一逻辑湖、Delta shortcut、OneCopy 数据移动。）为什么这里没有"每个项目一个 S3 bucket"的等价心智模型？
- Lakehouse SQL endpoint 与 Fabric Warehouse 的区别 —— Delta 之上的只读查询面 vs 单独编写的 T-SQL 数仓。（对应 README 对照表里的 Athena 类比。）
- Fabric 里的 medallion 架构：Bronze/Silver/Gold 各用什么 workload —— notebook（Spark）、Dataflow Gen2 还是 pipeline copy？各自的取舍。
- 怎么让 pipeline 幂等？（按 key 做 merge/upsert、按分区覆盖、watermark 检查。）要准备好被追问迟到数据（late-arriving data）怎么办。
- semantic model 的增量刷新与全量刷新 —— 何时用哪个、为什么。

## 阶段 3 —— 安全与治理（Lab 6，约 1–2 天）

- 把"分析师能看 Gold 但碰不了源表"这个需求，映射到 workspace 角色、item 权限、OneLake、SQL 权限和 semantic model 角色上。
- 用 Viewer 和 Contributor 身份做正向/负向访问测试；记录实际生效的路径。

**面试视角：**
- 权限是怎么叠加的？（workspace 角色 → item 权限 → SQL/semantic model 授权 → 行级安全。在数据层，最宽的授权生效。）
- Power BI/Fabric semantic model 里的 RLS 与 OLS。
- Purview 的定位：catalog/分类/血缘（元数据治理）vs 运行时授权（Fabric/SQL 授权）。不要混为一谈。
- Sensitivity label/MIP —— 它们实际强制执行的是什么？

## 阶段 4 —— DevOps：Terraform + Git CI/CD（Lab 7，约 3–4 天）

这是套件中"IaC"的那一半，也是常见面试话题。

- Terraform：workspace/设置/role assignment/Git 接线；批判性地读 plan（create vs replace vs destroy；成本和权限影响）。
- Git integration + `fabric-cicd` 或 `fab deploy`：参数化 workspace/item ID 和 DEV/TEST 绑定；仓库里零密钥；service principal 或 workload identity 只授权到目标 workspace。
- 修复演练：晋级到 TEST 的 notebook 仍绑定 DEV Lakehouse。
- 搭一个最小 CI：校验 → plan → 策略检查 → 审查 → apply/deploy。

**面试视角：**
- 什么该放 Terraform、什么放 Fabric Git、什么只能 portal 点击？（稳定的 Azure 资源放 Terraform；Fabric item *定义*放 Git；trial capacity 只能 portal —— 要知道这个限制。）
- Deployment pipeline（Fabric 原生多 stage）与 GitHub Actions/Azure DevOps 里的 fabric-cicd —— 取舍。
- 环境绑定（DEV/Test/Prod）如何保持参数化？Bindings JSON / deployment rules；绝不硬编码 GUID。
- Terraform plan 里有哪些必须在 apply 前抓住的坑？（force-new 替换、静默的权限授予、销毁有状态资源。）

## 阶段 5 —— 运维与 capstone（Lab 8、9、Capstone，约 1 周）

- **Lab 8** —— Capacity Metrics（CU 压力）与 Azure 成本视图；Spark 启动与 throttling；小文件问题；写事故报告。
- **Lab 9** —— break/fix 演练，一次一个。这些演练*直接*对应行为/情境面试题（"讲一个你诊断过的生产事故"）。
- **Capstone** —— 端到端每日分析工作流、从 Git 部署 Dev → Test、受保护的 Gold、可观测性、runbook。按原文通过完成测试。

**面试视角：**
- Fabric capacity unit：什么是 CU、什么导致 throttling、怎么读 Capacity Metrics 应用？（用你的 Athena/Glue 并发类比：CU = 共享弹性计算池，不是每作业一个集群。）
- 付费 capacity 的暂停、恢复、删除、停止；workspace 重新绑定的要求。
- 成本激增怎么查？（Azure Cost Management 按资源 → Capacity Metrics 按 workload → Fabric item 活动。）

---

## 最终面试冲刺（面试前约 2 天）

1. 用自己的话重写 README 的 AWS→Microsoft 对照表；加一列你在实验中学到的"坑"。预期问题：*"你会怎么把 X 从 AWS/Glue 迁移到 Fabric？"*
2. 把 6 个排障演练练到脱口而出 —— 面试官很喜欢 triage 场景：
   - 用户建不了 Lakehouse → capacity assignment / workspace 类型 / tenant 设置
   - REST API 403 → tenant SP 设置、身份类型支持、workspace 角色、scope
   - 表在 Explorer 可见但 SQL 查不到 → 注册/endpoint 同步
   - Terraform 要替换 capacity → 区域/SKU 变更、迁移 vs 替换
   - 用户看到了不该看的数据 → 找最宽的继承授权并收紧
   - 刷新时 throttling → 关联 capacity metrics、作业时间、优先级
3. 对以下话题要有干净利落的回答：medallion + 幂等、OneLake、权限分层、CU/throttling、Terraform 与 Git 的分工、CI/CD deployment rules，以及至少一个来自 break/fix 日的事故故事。
4. 练习讲一件你在 Fabric 上会做得和 AWS *不一样*的事（例如：没有每团队一个 S3 bucket —— OneLake 是租户级的，治理设计思路随之改变）。

## 顺序总览

| 周 | 阶段 | 实验 |
|---|---|---|
| 1 | 0–1 | 准备、Lab 0–3 |
| 2 | 2–3 | Lab 4–6 |
| 3 | 4 | Lab 7（Git/CI-CD） |
| 4 | 5 | Lab 8–9 + capstone + 面试冲刺 |

如果时间紧，每单位面试时间价值最高的实验是 **0、5、6、7**（边界、ingestion、安全、CI/CD）—— 这四个覆盖了 Fabric 数据工程面试的大部分考察点。