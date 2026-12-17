# Azure Lab — 自主执行契约（Lauren Tan 方法）

## 0. 意图复述

在现有 Microsoft Fabric trial（FTL4，Australia East）窗口内，使用本地官方 Fabric MCP、声明式 item 定义与 GitHub Actions，在专用工作区 `AutoLab` 中交付并逐项验证：

1. 可重跑、幂等、可观测的数据流水线（Bronze → Silver → Gold）
2. Medallion 建模与 Data Pipeline 编排
3. Power BI 语义模型（星型模型 + 度量 + DAX 验证）
4. DEV→TEST CI/CD（GitHub Actions + OIDC + fabric-cicd 或等效实现）
5. 成本与可观测性报告
6. 微软数据栈知识库

**硬护栏**
- 不创建任何付费 Azure/Fabric capacity（`enable_paid_capacity = false`）
- 不触碰现有学习工作区内容：`My workspace`、`FabricLearnerLab`
- 仓库零密钥；CI 只用 OIDC
- Azure budget 只是告警，不是花费停止开关
- 完成 = 可执行验证 PASS + 证据文件存在；build log 不算证明

## 1. 信任倒金字塔

### L1 确定性约束
- `labctl`：封装 Fabric REST/Azure CLI/OneLake DFS；写操作支持 `--dry-run`；统一 `--json` 输出与退出码
- `fabric/autolab/`：notebook/语义模型/pipeline 模板与 `.platform` 定义入 Git
- `checks/`：单元测试与静态策略检查（JSON Schema、无密钥、无付费资源、无学习工作区写入）
- `terraform validate` / `terraform plan` 策略断言（如触及 Terraform）

### L2 运行时验证
- `labctl verify <stage> --json`：打真实 Fabric API 探针并写 `artifacts/<stage>/summary.json`
- 不变量：幂等重跑行数不变；坏行隔离计数精确；DEV→TEST 绑定不泄漏；零成本 plan；零密钥
- 失败演练本身是测试：重复文件、坏日期、可空列

### L3 文字规则（最小）
- 根目录不放冗长 `AGENTS.md`；本契约与任务文档按需读取
- 任何纠错先变成确定性检查或更明确的错误信息，不靠追加 prose

### L4 人工审查
- 人只看 `artifacts/` 中的证据、Terraform plan 摘要、Actions run URL、成本报告
- 人工确认点：仅开工意图复述一次；其余由停止条件守门

## 2. Feature Map

| 需求 | 能力 | 命令 | 可执行验证 | 证据 |
|---|---|---|---|---|
| U0 基线 | MCP 接入、trial 工作区/容量只读检查 | `labctl doctor --json` | az 登录、Fabric token、trial 容量 active、MCP 配置存在 | `artifacts/stage0/summary.json` |
| U1 流水线基础 | 创建 AutoLab + AutoLakehouse；上传样例 CSV | `labctl bootstrap --json` | 工作区绑定 FTL4；Lakehouse 存在；CSV 在 OneLake | `artifacts/stage1/summary.json` |
| U2 Medallion | 创建 Bronze/Silver/Gold notebook + Data Pipeline；执行并验证 | `labctl deploy --json`；`labctl run pipeline --json`；`labctl verify medallion --json` | 作业成功；表存在；行数/幂等/隔离断言通过 | `artifacts/stage2/summary.json` |
| U3 Power BI | 在 Gold 上建语义模型（TMDL/定义）并验证 DAX 或模型结构 | `labctl deploy --json`；`labctl verify powerbi --json` | 语义模型 item 存在且包含度量/关系；DAX 查询返回一致结果（可用时） | `artifacts/stage3/summary.json` |
| U4 CI/CD | GitHub Actions 工作流 + OIDC/联邦凭据配置模板；DEV→TEST 部署检查 | `labctl verify cicd --json` | 工作流语法有效；无密钥；OIDC 配置存在；绑定不泄漏；无硬编码 GUID | `artifacts/stage4/summary.json` |
| U5 成本/可观测性 | 报告脚本 + 定时工作流 + runbook；Azure budget 分支 | `labctl report cost --json`；`labctl verify cost --json` | 报告通过 schema；预算配置/runbook 存在；容量状态已记录 | `artifacts/stage5/summary.json` + 报告 |
| U6 知识库 | 微软数据栈文档 + 链接检查 + 文字瘦身审计 | `labctl verify docs --json` | 必需章节存在；链接有效；no-prose 审计记录 | `artifacts/stage6/summary.json` |

## 3. 执行顺序与出口条件

- **U0**：`doctor` PASS；任何阻塞写入 decision log。
- **U1**：AutoLab 绑定 FTL4 Trial；不触碰现有工作区。
- **U2**：重复投递不重复入 Silver；坏行隔离；行数断言；pipeline 作业成功。
- **U3**：语义模型存在且有度量；DAX 或模型定义检查通过；trial 不允许时记录降级分支。
- **U4**：GitHub Actions 工作流与 `fabric-cicd` 配置校验通过；OIDC 说明/配置存在；不存 secret；绑定测试通过。
- **U5**：报告生成且 schema 校验通过；cron 工作流存在；Azure 订阅存在时配置 budget，否则分支 B 记录 N/A。
- **U6**：知识文档必需章节/链接检查通过；agent 面向文字已分类收敛。

## 4. 默认决策（无需追问）
- 歧义：选最小权限、可逆、零成本方案并记录 decision log
- 无订阅/订阅不可用：U5 走报告与容量可观测分支，不创建订阅
- MCP 缺能力：用 `labctl` 调用 Fabric REST API
- 限流/430：指数退避、延长间隔重试并记录
- 需要 SP 租户设置：允许仅开启 scoped 设置并记录回滚；禁止将密钥写入仓库
- 提交：feature 分支提交/推送；不直接改 main

## 5. 停止条件（仅这些会等人）
1. trial 过期导致无法执行
2. 需要付费资源
3. 请求超范围或不可逆
4. 单单元 3 轮修复仍失败（回滚至最后成功状态，记录 blocker）
