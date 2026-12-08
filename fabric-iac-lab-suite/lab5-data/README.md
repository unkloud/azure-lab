# Lab 5 数据集：合成零售订单 CSV（medallion ingestion 练习用）

给阶段二 Lab 5（CSV 落地 → Bronze → Silver/Gold Delta）准备的开箱即用数据集。
Lab 5 明确允许"公开**或生成**的 CSV"——这里选合成数据，因为排障演练
（重复投递、可空列、坏日期）需要**精确可控的脏数据注入点**，公开数据集反而要自己二次加工。

现有的 `FabricHandsOnLakehouse.dbo.publicholidays` 不适合本 lab：它已是 Delta 表
（相当于"银层"成品），没有原始 CSV 落地环节，也没有 watermark 场景。

## 文件清单（`sample/`，共 2700 行，约 228 KB）

| 文件 | 用途 |
|---|---|
| `orders_2024-03-01.csv` … `orders_2024-03-05.csv` | 5 天干净数据，各 300 行（基础增量加载） |
| `orders_2024-03-01_copy.csv` | 与 03-01 **字节级相同** → "同一份文件投递两次"演练 |
| `orders_2024-03-06.csv` | 脏数据日：8 行缺 `order_id`、5 行坏 `order_ts`、4 行负 `quantity` → 隔离/校验演练 |
| `orders_2024-03-07.csv`、`orders_2024-03-08.csv` | 多一个可空 `comments` 列 → schema 演进/可空列演练 |

## Schema

```
order_id      主键（ORD-#######，全局唯一）
customer_id   CUST-####
order_ts      ISO-8601 时间戳 ← watermark/增量加载列
store_id      ST-01..12
product_id    P-###
quantity      1-5（脏数据日含负数）
unit_price    两位小数
amount        quantity * unit_price
coupon_code   可空（约 80% 为空）
region        NA / EU / APAC
comments      仅 03-07/08 有，可空（schema 演进用）
```

## 重新生成

只依赖 Python 标准库。同 seed + 同参数 = 字节级可复现（这本身就是
"同名文件重投递"演练的验证手段：重跑后 `cmp` 两个文件应相同）。

```bash
cd lab5-data
# 干净 5 天
python3 generate_orders.py --out-dir sample --days 5 --rows-per-day 300 --start-date 2024-03-01 --seed 42
# 重复投递演练：复制一份（或用同 seed 重跑覆盖原文件名）
cp sample/orders_2024-03-01.csv sample/orders_2024-03-01_copy.csv
# 脏数据日（--dirty 保证三种坏行各至少一行）
python3 generate_orders.py --out-dir sample --days 1 --rows-per-day 300 --start-date 2024-03-06 --dirty --seed 99
# schema 演进了（多一个可空列）
python3 generate_orders.py --out-dir sample --days 2 --rows-per-day 300 --start-date 2024-03-07 --extra-column --seed 7
```

## 落到 OneLake

在 Lakehouse 的 **Files** 区域建 `landing/` 文件夹，把 `sample/*.csv` 上传进去
（portal 拖拽即可；lab 后期可换成 pipeline copy activity 从外部源落地）。
Bronze 笔记本读 `Files/landing/`，Silver/Gold 写 Delta 表。

## 与 Lab 5 要求的对应

| Lab 5 要求 / 排障演练 | 数据集里怎么练 |
|---|---|
| watermark / 增量加载 | 按 `order_ts`（或文件名日期）只处理新文件/新时间窗；重跑不重复 |
| 幂等重跑 | 同 seed 重新生成 → 字节相同 → 再跑一遍 pipeline，Silver/Gold 行数不变（按 `order_id` merge/upsert） |
| 重复文件投递 | `orders_2024-03-01_copy.csv`（同内容不同名）+ 同名覆盖重投递 |
| 可空列 / schema 演进 | 03-07/08 的 `comments` 列：Bronze 原样保留，Silver 决定演进策略（mergeSchema 还是拒收） |
| 坏日期 | 03-06 的 `not-a-date`、`2024-02-30T25:61:00`、`15/03/2024 14:22`、空值 → 隔离到 quarantine 路径，不污染 Silver |
| 缺主键 / 负数量 | 03-06 的空 `order_id`（无法去重/merge，应拒绝）、负 `quantity`（业务规则校验） |
| 运行可观测性 | 每次 run 记录：run ID、输入行数（300/天）、输出行数、拒绝行数（03-06 应约 17 行被拒） |

## 建议的三层形态（自己动手建，这里只给契约）

- **Bronze**：`landing/*.csv` 原样落 Delta（加 `_ingest_ts`、`_source_file`、`_run_id` 列），不做清洗。
- **Silver**：按 `order_id` upsert；校验 `order_ts` 可解析、`order_id` 非空、`quantity > 0`；
  坏行进 `quarantine` 表并计数；处理 03-07 起的 `comments` 新列。
- **Gold**：聚合表（如按日/区域/门店的销售额），从 Silver Delta 读，供 SQL endpoint 查询。

## 想要真实数据的替代方案

- **NYC TLC 出租车行程**（官方月度 CSV，含 `pickup_datetime`，适合 watermark）：
  https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
  缺点：单月文件几百 MB，trial capacity 上跑得肉疼，且脏数据（坏日期/缺主键）仍要自己注入。
- **Citi Bike / Divvy 骑行数据**：更小、带时间戳，同样需要自己造脏行。

对 Lab 5 的目标（幂等、增量、隔离、可观测）来说，合成数据是练习效率最高的选择；
真实数据更适合留到 capstone 阶段加一个"外部源落地"环节。
