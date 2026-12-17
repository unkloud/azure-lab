# AutoLab 成本与可观测性 Runbook

## 已实现的护栏
- 默认 `enable_paid_capacity = false`；本次只有 FTL4 Trial 容量被 AutoLab 使用。
- `Premium Per User - Reserved` (PP3) 容量存在但绝不用于 AutoLab、不修改。
- **Azure budget 只是告警，不是硬上限**；它不会自动停止 Fabric capacity。
- `labctl report cost` 生成 `reports/cost-report-<date>.json` 与 `.md`，内容包含：
  - Fabric capacities（含 trial 名称/区域/状态/SKU）
  - workspaces 与 capacity 绑定、licensingMode
  - Azure 账号上下文（仅只读；不存储凭据）
  - budget 策略说明（只通知，不停资源）
- `.github/workflows/cost-report.yml` 每周一 UTC 00:00 定时运行（也可手动 `workflow_dispatch`），使用 OIDC 登录并提交新报告。

## 发现成本异常时的排障顺序
1. 查看 `reports/cost-report-*.md` 与 Fabric Admin / Capacity Metrics 中的 CU 消耗趋势。
2. 定位 workspace/item 活跃作业（Monitoring hub / job instances）；区分计算消耗与存储/OneLake 请求。
3. 若是 trial 容量：查看 trial 到期日与 Capacity Metrics 的 throttling；必要时取消活跃 Spark 会话或错峰作业。
4. 若是付费 capacity：评估暂停/恢复（workspace 会受影响，需要先确认是否有其他 workspace 依赖该 capacity）；Azure budget alert 只负责通知。
5. 遵守护栏：不为了排障创建新付费 capacity；变更前先 `terraform plan` 审查并记录决策日志。

## 本次运行身份说明
- 当前 `az` 默认身份是 tenant-level `fabriclearner@xwangauoutlook.onmicrosoft.com`（Fabric trial 用户）。
- `az account list` 另有一个 Pay-As-You-Go 订阅属于 `xwang.au@outlook.com`，本次不切换、不用它创建任何计费资源。
- Azure budget 配置因此记录为分支 B（未配置 Azure budget），只做 Fabric 侧容量与成本可观测性报告；这是自主执行的默认决策并已记录到 `notes/decision-log.md`。
