# Run Log — AutoLab 自主执行

## 意图复述（开工，2026-12-17）
目标：在现有 Fabric trial（FTL4，Australia East，captured `98c546b5-8de8-4f9f-a340-c46e147dc7d3`）窗口内，创建只属于自己的工作区 `AutoLab`，端到端完成：数据流水线（bronze/silver/gold）、Medallion 建模、Power BI 语义模型、CI/CD（GitHub Actions + OIDC）、成本/可观测性报告、微软数据栈知识库。每一步必须可验证并产出证据到 `artifacts/<stage>/summary.json`。

假设：
- 当前登录身份 `fabriclearner@xwangauoutlook.onmicrosoft.com` 可访问 Fabric trial；不触碰 `My workspace` 与 `FabricLearnerLab` 已有内容。
- 现有 Node v25.6.1 满足 `@microsoft/fabric-mcp` 的 `node >= 22` 要求；npx 绝对路径 `~/.nvm/versions/node/v25.6.1/bin/npx`。
- 不创建付费容量；不触碰 `Premium Per User - Reserved`（PP3）容量。
- Azure 订阅存在（Pay-As-You-Go，登录身份 `xwang.au@outlook.com`），但默认 az 身份为 tenant-level account `fabriclearner`；U5 成本/预算需显式选择权衡并记录。
- 所有运行证据以真实 API 输出或文件内容为准。

## 执行日志
- 2026-12-17: 完成只读预检；开始写入契约与日志。

## 执行进度（真实证据）
- U0 PASS: `artifacts/stage0/summary.json`（Fabric token/API、FTL4 Trial active、MCP 配置、Node 检查均 true）。
  - MCP 已配置到 `~/.config/opencode/opencode.json`：`fabric-mcp` -> npx `/home/ew/.nvm/versions/node/v25.6.1/bin/npx -y @microsoft/fabric-mcp@1.9.0 server start --mode all`。
  - Capacity: `98c546b5-8de8-4f9f-a340-c46e147dc7d3` (`Trial-20261206T005132Z-63g57ebf5EiBCJ6INsKHTQ`, FTL4, Australia East, Active)；另有 `Premium Per User - Reserved` (PP3) **未使用**。
- U1 PASS: `artifacts/stage1/summary.json`（AutoLab `2a687011-aaf5-4993-92e7-58f0c217c0ea` 绑定 FTL4 Trial；AutoLakehouse `470053cb-bb77-4328-adc7-0d323dcbecdf`；OneLake `Files/landing` 9 个样例 CSV 上传完成）。
- U2 修复与验证：
  - 首次 pipeline 运行在 Silver 收到 430 `TooManyRequestsForCapacity`，pipeline job `cc59bee4-2849-421e-8059-16db555dda58` Failed；Bronze 子作业 `ddb9447b-4d76-4868-b78b-c6f4239030c1` Completed。
  - 将 pipeline 活动 policy 改为 retry=2 / retryIntervalInSeconds=90 并重新部署。
  - 发现 Silver 首次写入分支未对同 `order_id` 去重（全部 9 文件首载产生 2683 行而非 1500）；按纠错→确定性检查原则：保留原学习 notebook 不动，在 `fabric/autolab/notebooks/silver_transform.ipynb` 修复为先按 `order_id` 取最新 `_ingest_ts` 去重→建空 Delta 表→MERGE，且 0 行时跳过写；`verify stage2` 的期望值由 CSV 确定性计算并与实际 Delta `_delta_log` 重放核对。
  - reset notebook (`autolab_reset_medallion`) job `a39bfa39-4a1e-4b7a-b4a8-63343f2e3876` Completed；Silver 重跑 job `c14681c6-04db-4bdc-8e91-b708a65c5743` Completed（13:12:31）；Gold job `2fb856e5-c11a-4589-b5e0-1ca4907c7b42` Completed（13:15:04）。
  - `verify stage2 --set-baseline` => BASELINE_SAVED：Bronze 2700、Silver 1500、quarantine 17、Gold 180，全部等于 CSV 期望；notebook 绑定 AutoLakehouse、pipeline 三层依赖均通过。
- U3 PASS: `artifacts/stage3/summary.json`：DirectLake semantic model `AutoLab_Orders_Model` (`d2599d43-d6e9-455c-ab48-1799c02bf616`) 从 AutoLakehouse `gold_orders_daily` 创建；补充 TMDL 度量（Total Amount / Total Orders / Total Quantity）；Power BI `executeQueries` DAX 探针 HTTP 200，返回 `[gold_rows]=180` 与 Gold 行数一致。
- U4 预配置与验证: `artifacts/stage4/summary.json` PASS：`.github/workflows/fabric-ci.yml` 使用 `id-token: write` + `azure/login@v2` OIDC；应用 `AutoLab-CI` appId `d80ee67f-a34f-4587-85de-4615ef1f42fc`（无 passwordCredential）配置 GitHub 联邦凭据；SP `b09a1020-96b9-473f-b3b7-e8132bc17ec9` 在 AutoLab 与 AutoLab_TEST 均为 Contributor；`AutoLab_TEST` (`c9526937-f6d4-483b-99f7-39a78112277e`) 绑定同一 FTL4 trial；`labctl promote-test` 已将 notebooks/pipeline 复制到 TEST 并重映射 ID，绑定验证无 DEV ID 泄漏；参数文件 `fabric/autolab/config/{dev,test}.json` 无硬编码 GUID。
- U5 PASS: `artifacts/stage5/summary.json`：`reports/cost-report-20261217.json` + `.md` 生成并通过 schema 检查；cost-report workflow 每周 cron + OIDC；runbook 存在；AutoLab 仅使用 trial capacity；Azure budget 分支记录为 N/A（只通知，不停资源）。
- U6 PASS: `artifacts/stage6/summary.json`：`docs/microsoft-data-stack.md` 必需章节/本地链接检查通过；`AGENTS.md` 极简；`docs/no-prose-audit.md` 已记录。
  - U2 最终幂等验证（真实 pipeline 重跑）：更新后的 pipeline job `e8d4c097-dab4-486d-ba84-1fcb49480101` **Completed**（start 13:15:48Z, end 13:22:16Z，含 Silver/Gold 在 trial 430 后的 retry backoff）；`verify stage2 --compare-baseline` => **PASS**，bronze/silver/quarantine/gold/watermark 行数与 baseline 完全一致（2700/1500/17/180/1），`etl_run_log` 5 → 8（每次 pipeline run 三个 stage 各加 1 条），证明重复运行幂等。
- U4 最终 CI/CD 证据：GitHub Actions `fabric-ci` run **50062988747** SUCCESS（`https://github.com/unkloud/azure-lab/actions/runs/50062988747`）：
  - validate job：静态检查 + `labctl self-test` 通过；
  - deploy-test job：Azure OIDC 登录成功（无 client secret）；`labctl promote-test` 成功；`labctl report cost` 在 OIDC SP 身份下成功生成报告；`labctl verify cicd` 通过（binding 无 DEV 泄漏、TEST pipeline ID 重映射、无硬编码 GUID、OIDC 配置均 PASS）。
  - OIDC 实际 subject 是 GitHub immutable format：`repo:unkloud@35655311/azure-lab@1487748065:ref:refs/heads/agent/autolab`；已为该 subject 添加 federated credential（并保留普通 branch subject credential）。
  - 首次 workflow run 50062055192 失败于 OIDC subject 不匹配；修复后 run 50062161599（验证 OIDC + CI Graph skip）与 50062988747 均 success。
  - GitHub Actions Node20 deprecation 仅 warning，不影响运行结果。
- 最终 CI 验证：`fabric-ci` run **50063759471** SUCCESS（`https://github.com/unkloud/azure-lab/actions/runs/50063759471`），validate（静态检查+self-test）与 deploy-test（OIDC 登录 → promote-test → OIDC 身份生成 cost report → verify cicd）全部步骤成功；运行后本地 `./labctl verify stage4` 再次 PASS，latestCiRun 已记录。
