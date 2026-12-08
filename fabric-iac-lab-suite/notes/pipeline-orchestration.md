# Fabric Pipeline 编排 · bronze → silver → gold

> 把三个 notebook（`bronze_ingest` / `silver_transform` / `gold_aggregate`）串成一条
> 可调度、可重试、可观测的 pipeline。对应 `etl-pipeline-design.md` §3.6 的落地，
> 也是 Capstone（端到端每日分析工作流）的骨架。

配套代码：
- `notebooks/bronze_ingest.ipynb`
- `notebooks/silver_transform.ipynb`
- `notebooks/gold_aggregate.ipynb`

## 0. 拓扑

```mermaid
flowchart TD
    SCHED[Schedule 每日触发] --> P[etl_orders_pipeline]
    P --> B[Notebook: bronze_ingest]
    B --> SV[Notebook: silver_transform]
    SV --> G[Notebook: gold_aggregate]
    SV -.拒绝率超阈值时 fail.-> FAIL[run 失败 → 通知/告警]
    B -.失败.-> FAIL
    G -.失败.-> FAIL
```

Fabric pipeline 的活动依赖默认就是 **on-success 链式**：前一个 activity 失败，
后续不执行。所以 bronze 失败时 silver/gold 自动不会跑——不需要额外条件活动。

## 1. Pipeline 结构

| # | Activity | 类型 | 说明 |
|---|---|---|---|
| 1 | `nb_bronze` | Notebook | 指向 `bronze_ingest`，绑定目标 Lakehouse |
| 2 | `nb_silver` | Notebook | 指向 `silver_transform`；**内含拒绝率门禁**（见 §2） |
| 3 | `nb_gold` | Notebook | 指向 `gold_aggregate` |

三个 notebook activity 依次串联，全部绑定**同一个 Lakehouse**（否则相对路径
`Files/landing` 和未限定表名都解析不到）。

## 2. 拒绝率门禁：三种实现，先选最简单的

设计文档 §3.3 要求"拒绝率 > 阈值时 fail"。Fabric 里有三种做法：

| 方案 | 做法 | 取舍 |
|---|---|---|
| **A. notebook 内 raise（推荐起步）** | `silver_transform` 算出 `reject_rows / input_rows`，超 `REJECT_RATE_MAX` 就 `raise`，pipeline 自动 fail | 最少活动单元；阈值和转换逻辑耦合在一个文件里 |
| B. 独立 gate notebook | silver 之后加一个小 notebook，查 `etl_run_log` 最新 silver 记录，超阈值就 raise | 阈值与转换解耦、可被多条 pipeline 复用；多一个 activity |
| C. Lookup + If Condition | Lookup activity 对 lakehouse SQL endpoint 跑 `SELECT rejected_rows*1.0/input_rows FROM dbo.etl_run_log WHERE ...`，If Condition 判断后决定走 gold 还是失败路径 | Fabric 原生、运行历史里可见；但需要 run_id 关联（见 §3），且"失败路径"要自己设计 |

**Lab/Capstone 用 A**：在 `silver_transform.ipynb` 的 Config cell 加
`REJECT_RATE_MAX = 0.10`，run log 写完后判断、超了就 `raise RuntimeError`。
面试时讲 B/C 的解耦与可见性，说明你知道取舍。

> 注意顺序：先写 run log 再 raise——即使 fail，这次 run 的输入/拒绝行数也要留痕，
> 否则你恰恰在最需要数据的时候丢了数据。

## 3. run_id 关联

每个 notebook 自己生成 `RUN_ID` 写进 `etl_run_log`。若想让 pipeline 层（方案 C 的
Lookup、或监控）按同一个 run_id 串联三个 stage，需要把 pipeline 的 run 标识传进
notebook——Fabric 的 notebook activity 支持配置 Parameters，notebook 内的读取方式
以你租户的 Fabric 版本为准；**若不可用或不想折腾，就保持现状**：各 stage 独立
run_id，用 `stage` + `logged_ts` 在 `etl_run_log` 里按时间关联。对面试来说这反而
是个好谈点："编排层和执行层的关联键是设计决策，不是理所当然存在的。"

## 4. Schedule、retry、通知

- **Schedule**：pipeline 编辑器 → Settings → Schedule，设每日触发（Capstone 的
  "每日分析工作流"就靠它）。Fabric 没有原生"文件到达即触发"，事件驱动要靠外部
  （Logic Apps / Event Hub → Web hook activity），Lab 阶段用 schedule 即可。
- **Retry**：每个 activity 的 Settings 里可配 retry 次数/间隔——适合 Spark 启动
  抖动、throttling 这类瞬时错误（Lab 8 的主题）。注意：**数据质量 fail 不该靠
  retry 解决**，retry 只救瞬时故障。
- **通知**：pipeline Settings 里可配 on-failure 邮件通知；Capstone 里再叠加
  Azure 告警规则查 `etl_run_log`。

## 5. 监控与可观测性（三层）

| 层 | 看什么 | 工具 |
|---|---|---|
| 编排层 | 每次 run 的状态、耗时、哪个 activity 挂了 | Fabric **Monitor hub** / pipeline 运行历史 |
| 数据层 | 每个 stage 的输入/输出/拒绝行数 | `etl_run_log` 表（SQL endpoint 直接查） |
| 资源层 | CU 压力、throttling | Capacity Metrics 应用（Lab 8） |

一条常用的排查 SQL：

```sql
SELECT run_id, stage, input_rows, output_rows, rejected_rows, status, logged_ts
FROM dbo.etl_run_log
ORDER BY logged_ts DESC;
```

## 6. Git / CI/CD 接线（Lab 7 预告）

- pipeline 和三个 notebook 的**定义**都进 Fabric Git 工作区，`fabric-cicd` 晋级
  DEV→TEST→PROD；Terraform 只管 workspace / capacity / Git 接线（控制平面）。
- 环境差异（目标 Lakehouse、阈值）通过 Git 分支 + deployment rules / Bindings 处理，
  **不在定义里硬编码 workspace GUID 或 lakehouse 名**。
- 这正是"notebook 内容放 Git、不放 Terraform state"的落地场景。

## 7. AWS 对照

| AWS | Fabric |
|---|---|
| Step Functions state machine | Fabric pipeline（活动依赖 + retry + schedule） |
| MWAA / Airflow DAG | 同上（Fabric 无独立调度器，schedule 内建在 item 上） |
| Step Functions 的 Fail/Catch 分支 | If Condition / activity 失败即停 + 通知 |
| CloudWatch alarms on metrics | Monitor hub + Capacity Metrics + 对 `etl_run_log` 的 Azure 告警 |

## 8. 面试讲述要点

> "三个 Spark notebook 各管一层，由一条 Fabric pipeline 按 on-success 串起来，
> 每日 schedule 触发。数据质量门禁用拒绝率阈值——超了就让 run 失败而不是静默
> 通过，且 fail 前先把 run log 写全。可观测性分三层：Monitor hub 看编排、
> etl_run_log 看数据、Capacity Metrics 看资源。定义进 Git 走 fabric-cicd 晋级，
> Terraform 只管控制平面。"

预期追问：
- **为什么不用一个 notebook 全做完？** → 换来 per-stage 的运行可见性、独立重试、
  失败隔离（silver 挂了 gold 不会拿脏数据跑）。
- **retry 和告警的边界？** → retry 只救瞬时故障（启动抖动/throttling）；数据质量
  问题必须 fail + 告警，重试一万次数据也不会变好。
- **事件驱动怎么做？** → Fabric 无原生文件到达触发；Web hook activity + 外部
  Logic Apps/Event Hub，或退而求其次用高频 schedule。

## 9. 动手步骤

1. 在目标 Lakehouse 上确认三个 notebook 已存在并各自手动跑通（bronze→silver→gold）。
2. 新建 pipeline `etl_orders_pipeline`，加三个 Notebook activity 依次串联，
   全部指向对应 notebook、绑定同一 Lakehouse。
3. 在 `silver_transform.ipynb` Config 加 `REJECT_RATE_MAX`，run log 之后加门禁判断
   （方案 A）。
4. 手动 Run Once 验证全链；故意把阈值调到 0 制造一次 fail，看 pipeline 是否停住、
   run log 是否留痕。
5. （Capstone 时）配每日 Schedule + on-failure 通知。
