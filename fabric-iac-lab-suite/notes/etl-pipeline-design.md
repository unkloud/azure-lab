# ETL Pipeline 设计 · Lab 5（medallion / ELT）

> 把 `lab5-data/sample/` 的订单 CSV 变成可信分析表，覆盖 Lab 5 全部不可妥协项：
> 幂等重跑、watermark 增量、schema 校验、隔离路径、运行可观测性。
>
> 术语：这是 **ELT**——先把原始数据原样落进 OneLake，再在湖内用 Spark 转换。面试点出这个区别是加分项。

配套代码：
- `notebooks/bronze_ingest.ipynb` — Bronze 骨架
- `notebooks/silver_transform.ipynb` — Silver 骨架
- `notebooks/gold_aggregate.ipynb` — Gold 骨架
- `notes/pipeline-orchestration.md` — Fabric pipeline 编排设计（schedule/retry/拒绝率门禁）

## 0. 一图看懂

```mermaid
flowchart TD
    SRC[CSV 源 / 外部系统] -->|上传或 copy activity| LAND[Files/landing 原始区<br/>不可变, 按日命名]
    LAND -->|bronze_ingest notebook| BR[bronze_orders Delta<br/>原样 + _ingest_ts/_source_file/_run_id]
    BR -->|_ingest_ts > watermark| SV[silver_orders Delta<br/>校验 + 按 order_id merge]
    SV -->|坏行| Q[silver_orders_quarantine<br/>+ _reject_reason]
    SV -->|聚合| GD[Gold Delta<br/>按日/区域/门店]
    GD --> SEP[SQL analytics endpoint]
    SEP --> SM[semantic model / Power BI]
    ORCH[Fabric pipeline<br/>schedule + retry] -.编排.-> BR
    ORCH -.编排.-> SV
    ORCH -.编排.-> GD
    WM[(etl_watermark)] -.-> SV
    LOG[(etl_run_log<br/>输入/输出/拒绝行数)] -.-> BR
    LOG -.-> SV
```

## 1. 前提

- 源数据：`lab5-data/sample/*.csv`（schema 见 `lab5-data/README.md`）。
- 一个 Lakehouse（如 `FabricHandsOnLakehouse`），**notebook 必须绑定到它**。
- CSV 先上传到 Lakehouse 的 `Files/landing/`。
- 表用扁平命名（Lakehouse 内没有任意 schema；SQL endpoint 里显示为 `dbo.<name>`）：

| 表 | 层 | 作用 |
|---|---|---|
| `bronze_orders` | Bronze | 原样 + 元数据列 |
| `bronze_file_ledger` | Bronze | 已处理文件清单（幂等） |
| `silver_orders` | Silver | 清洗后主表（按 order_id upsert） |
| `silver_orders_quarantine` | Silver | 被拒行 + 原因 |
| `etl_watermark` | 控制 | 已处理的最大 `_ingest_ts` |
| `etl_run_log` | 控制 | 每次 run 的输入/输出/拒绝行数 |

## 2. 分层职责

| 层 | 存什么 | 做什么 | 不做什么 |
|---|---|---|---|
| Landing | 原始 CSV | 只落地、不可变 | 不转换 |
| Bronze | 原样 + `_ingest_ts`/`_source_file`/`_run_id` | append；跳过重投递文件；schema 宽容 | 不清洗、不去重 |
| Silver | 可信、去重、类型化 | 校验、按主键 merge、坏行隔离 | 不丢坏行（进 quarantine） |
| Gold | 业务聚合 | 面向 BI 的聚合 | 不做明细清洗 |

## 3. 关键设计决策（面试的"为什么"）

### 3.1 幂等：重跑不产生重复

两道防线：

1. **Bronze 文件清单**：`bronze_file_ledger` 记录已处理的 `_source_file`，重投递的文件
   （如 `orders_2024-03-01_copy.csv` 或同名覆盖）直接跳过，连 Bronze 都不进。
2. **Silver 按主键 merge**：即使 Bronze 混入重复，`silver_orders` 用 `order_id` 做
   Delta merge/upsert，最终结果仍一致。

> 为什么 merge 而不是 delete+insert：merge 能同时处理"新增"和"更新"，对迟到/修正数据天然友好。

### 3.2 增量：watermark 用 `_ingest_ts`，不用 `order_ts`

- watermark = Silver 已处理的最大 `_ingest_ts`，存在 `etl_watermark`。每次只读
  `_ingest_ts > watermark` 的 Bronze 行。
- **为什么不用业务时间 `order_ts`**：迟到数据的 `order_ts` 很旧，若按它做 watermark 会落在
  水位之下被漏掉，除非再维护一个"回看窗口"。而按 `_ingest_ts`（数据何时进湖），迟到文件
  落湖时 `_ingest_ts` 是新的，必然被下一次 run 捞到，再靠 merge 对账。
- Fabric pipeline 的 copy activity **没有** Synapse/ADF 那种原生 watermark，需自建控制表
  （本设计即如此）。

### 3.3 数据质量门禁：quarantine + 拒绝率阈值

- 校验规则：`order_id` 非空、`order_ts` 可解析、`quantity > 0`。
- 坏行进 `silver_orders_quarantine` 并记 `_reject_reason`，**不让单行坏数据搞挂整个 run**。
- 但要设阈值：拒绝率 > X% 时 fail 并告警（骨架里已产出 `reject_rows`，阈值判断在 pipeline
  层加）。
- 对应 03-06 脏数据日（约 17 行应被拒）。

### 3.4 Schema 演进

- Bronze 写入开 `mergeSchema=true`，宽容接收新列；缺 `comments` 的批次补 `null`。
- Silver 显式决策：本设计选择"演进"（把 `comments` 带进 `silver_orders`）。
  **把选择写进文档**比默默处理更加分。
- 对应 03-07/08 多出的 `comments` 列。

### 3.5 Workload 选型

| 选项 | 适合 | 取舍 |
|---|---|---|
| Notebook (Spark) | Bronze/Silver/Gold | 控制力最强、可测试，贴合 Databricks/Glue 经验 ← 本设计 |
| Dataflow Gen2 | 简单低代码转换 | 托管、Power Platform 血缘，但 merge/quarantine 写起来别扭 |
| Copy activity | 纯搬运 | 不做转换；落 Bronze 可用，但加元数据列仍需 notebook |

### 3.6 编排与可观测性

- 用 **Fabric pipeline** 串 bronze→silver→gold（schedule 触发、retry、on-success 链式），
  而不是全塞一个 notebook——换来运行可见性、重试、监控。
- 每次 run 往 `etl_run_log` 写：`run_id`、stage、输入/输出/拒绝行数、状态、时间。
- 配合 Capacity Metrics 看 CU 压力（Lab 8）。

## 4. 运行步骤

1. 在 Lakehouse 的 **Files** 区建 `landing/`，上传
   `lab5-data/sample/orders_2024-03-01.csv … 03-05.csv`（先只放干净 5 天；脏文件留给演练）。
2. 新建 notebook **绑定到该 Lakehouse**，导入/粘贴 `notebooks/bronze_ingest.ipynb`，运行。
3. 新建 notebook，导入/粘贴 `notebooks/silver_transform.ipynb`，运行。
4. 验证（见第 5 节）。

> 重跑验证幂等：再点一次运行，`silver_orders` 行数应不变；把 `orders_2024-03-01_copy.csv`
> 也丢进 landing 再跑，行数仍不变。

## 5. 与 Lab 5 要求 / 排障演练的对应

| Lab 5 要求 / 演练 | 本设计如何满足 | 验证方法 |
|---|---|---|
| 幂等重跑 | 文件清单 + order_id merge | 重跑行数不变 |
| 重复投递 | `orders_2024-03-01_copy.csv` 被清单跳过 | Bronze/Silver 无重复 |
| watermark / 增量 | `_ingest_ts` 控制表 | 只处理新行 |
| schema 演进 | `comments` 列 mergeSchema | Silver 有 comments |
| 坏日期 / 缺主键 / 负数量 | quarantine + `_reject_reason` | 03-06 约 17 行被拒 |
| 运行可观测性 | `etl_run_log` | 查输入/输出/拒绝行数 |

## 6. AWS 对照（你的锚点）

| AWS | Fabric |
|---|---|
| S3 raw bucket | OneLake `Files/landing` |
| Glue job (Spark) | Fabric notebook |
| Glue catalog / crawler | Lakehouse SQL endpoint / OneLake 元数据 |
| Athena | SQL analytics endpoint |
| Step Functions / MWAA | Fabric pipeline |
| S3 event → Lambda | 无原生事件触发，以 schedule 为主（事件驱动需 Logic Apps/Event Hub 外部编排） |

## 7. 面试讲述要点（30–60 秒）

> "我用 medallion 分层：Bronze 原样落 Delta 加元数据、用文件清单跳过重投递；Silver 按主键
> merge 做幂等、坏行进 quarantine 并设拒绝率门禁；Gold 出聚合给 BI。增量用 ingest-time
> watermark 加 merge 对账来处理迟到数据。Fabric pipeline 编排、run log 记录输入/输出/拒绝
> 行数。item 定义放 Git 走 CI/CD，Terraform 只管控制平面。"

预期追问：
- **迟到数据怎么办？** → ingest-time watermark + merge（3.2）。
- **为什么不全量刷新？** → 成本/规模；watermark 只读增量。
- **坏数据会丢吗？** → 不会，进 quarantine，且有拒绝率门禁防止静默污染。
- **Workload 为什么选 notebook？** → 控制力 + 可测试（3.5）。

## 8. 后续

- ~~Gold notebook（从 Silver 聚合）~~ → 已完成：`notebooks/gold_aggregate.ipynb`
- ~~Fabric pipeline：编排 + schedule + 拒绝率阈值告警~~ → 设计完成：
  `notes/pipeline-orchestration.md`（动手步骤见其 §9）
- CI/CD：item 定义进 Fabric Git，`fabric-cicd` 晋级 DEV→TEST→PROD；Terraform 管
  workspace/capacity/Git 接线。（Lab 7）
- 把 `notes/interview-qa.md` 里"数据平台"几题用这个 pipeline 的证据填上。
