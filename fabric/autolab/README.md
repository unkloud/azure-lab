# AutoLab Fabric 声明式资产

- `notebooks/`: Bronze / Silver / Gold / reset notebooks 源（由 `labctl deploy` 转换成 Fabric notebook 定义并绑定 AutoLakehouse）。
- `config/dev.json`、`config/test.json`: 按名称参数化的部署目标（无硬编码 GUID）。
- 本地驱动：`./labctl deploy`（DEV）、`./labctl promote-test`（DEV→TEST 带 ID 重映射与绑定安全验证）。
- 每次 `labctl verify` 的真实输出写入根目录 `artifacts/<stage>/summary.json`。
