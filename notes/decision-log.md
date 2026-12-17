# Decision Log — AutoLab 自主执行

格式：日期 | 问题 | 选项 | 决策 | 理由 | 证据/影响 | 可逆

| 日期 | 问题 | 选项 | 决策 | 理由 | 证据/影响 | 可逆 |
|---|---|---|---|---|---|---|
| 2026-12-17 | 使用哪个 Node 版本运行 Fabric MCP | 现有 v25.6.1 / 安装 LTS v26.15.0 | 使用现有 v25.6.1，npx 绝对路径 | 满足 `node >= 22`，零安装、零环境变更 | `node -v`=v25.6.1；npm registry package engines `>=22.0.0` | 是 |
| 2026-12-17 | 目标工作区 | 复用现有 / 新建 | 新建 `AutoLab`，绑定 FTL4 trial capacity | 与学习用工作区隔离，可重复创建与清理 | Fabric API 只读列表显示不存在 AutoLab | 是 |
| 2026-12-17 | 是否使用 PP3 capacity | 使用 / 不使用 | 不使用；仅使用 FTL4 Trial | 避免任何付费容量消耗；遵守硬护栏 | `/v1/capacities` 中存在 `Premium Per User - Reserved` (PP3)，不触碰 | 不适用 |
| 2026-12-17 | Azure 成本/预算身份 | 切换订阅身份 / 只做 Fabric 侧报告并记录 N/A | 优先用 Fabric API 报告 + GitHub Action 定时任务；Azure budget 作为可选分支并记录订阅身份 | 不因身份切换阻塞；不创建新订阅；不泄露凭据 | `az account list` 显示 Pay-As-You-Go 属于 `xwang.au@outlook.com` | 是 |

| 日期 | 问题 | 选项 | 决策 | 理由 | 证据/影响 | 可逆 |
|---|---|---|---|---|---|---|
| 2026-12-17 | Pipeline 首次运行 Silver 430 throttling | 提高并发 / 重试与错峰 | 保留单活动依赖；设置 retry=2, interval=90s；恢复用独立 Notebook 错峰 | trial FTL4 共享 Spark 池限制；不创建更大 capacity | pipeline job cc59bee4 Failed；Silver 后续独立 job c14681c6 Completed | 是 |
| 2026-12-17 | Silver 首载重复 order_id 导致 2683 行 | 修改学习 notebook / 新增 AutoLab notebook | 不碰原 `fabric-iac-lab-suite/notebooks`；在 `fabric/autolab/notebooks/silver_transform.ipynb` 加去重与 MERGE | 保持用户既有改动隔离；检查先于文字 | verify stage2 baseline 显示 Silver=1500=CSV unique order ids | 是 |
| 2026-12-17 | CI/CD 身份 | 存 client secret / OIDC | 创建 AutoLab-CI app + GitHub federated credentials，无 client secret | 仓库零密钥要求 | `az ad app show` passwordCredentials=[]；SP Contributor 于 AutoLab / AutoLab_TEST | 可删除 app |
| 2026-12-17 | 语义模型建模方式 | Import / DirectLake | DirectLake from OneLake `gold_orders_daily`，用 TMDL updateDefinition 加度量 | 免数据复制与导入刷新；DAX 可直接验证 | DAX executeQueries 返回 gold_rows=180 | 是 |
| 2026-12-17 | Azure subscription 与默认身份不同 | 切换订阅 / 保持当前身份 | 保持 `fabriclearner` tenant-level 身份；不操作 `xwang.au@outlook.com` 订阅 | 不改变登录上下文；不创建计费资源 | `az account list` 显示两个上下文；cost report 记录账号上下文 | 是 |
| 2026-12-17 | test 工作区创建/绑定 | 让 SP 创建 workspace / 用户预先创建 | 由用户身份创建 AutoLab_TEST 并赋 SP Contributor | 租户设置 SP 不允许创建 workspace（`ServicePrincipalAccessGlobalAPIs=false`），SP 可调用公共 API 为 true | Tenant settings 只读输出；workspace roleAssignments 验证 | 是 |

| 日期 | 问题 | 选项 | 决策 | 理由 | 证据/影响 | 可逆 |
|---|---|---|---|---|---|---|
| 2026-12-17 | GitHub OIDC federated credential subject 格式 | 普通 repo:owner/repo / immutable repo:owner@id/repo@id | 两种 subject 都保留；以实际日志中的 immutable subject 为准 | GitHub 实际签发 immutable subject；OIDC 不匹配会 AADSTS700213 | run 50062055192 失败日志、run 50062988747 success | 是 |
| 2026-12-17 | CI 中是否校验 Microsoft Graph app/federation | 强依赖 / 本地完整校验 + CI 跳过 Graph 读取 | CI 内跳过 az ad Graph 读取（SP 无 Graph app read），仍执行 live Fabric binding/role 检查；本地完整校验 | 避免为读取 app 元数据授予过宽 Graph 权限，保持最小权限 | verify stage4 本地 PASS 且 latestCiRun success；CI 中 promote-test/verify cicd 均成功 | 是 |
