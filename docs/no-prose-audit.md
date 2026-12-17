# Agent 面向文字审计（No-Prose Audit）

按 Lauren Tan 的方法：先盘点 agent 会读到的非结构化文字，将可机械化的规则转成确定性检查，只保留无法自动化的判断。

| 文件 | 类型 | 处理 | 理由 |
|---|---|---|---|
| `docs/autonomy-contract.md` | 任务契约 | 保留（按需读取） | 目标、硬护栏、停止条件无法完全用代码替代；命令与验证规则已尽量编码为 `labctl` |
| `notes/run-log.md` / `notes/decision-log.md` | 运行证据/决策 | 保留（审计用） | 供人审查验证产物，不作为硬性提示重复堆叠 |
| `AGENTS.md` | 根指令 | 极简保留 | 仅保留判断/停止条件和入口路径；不重复 CLI 用法与检查逻辑，避免 prose 债务 |
| `docs/microsoft-data-stack.md` | 知识文档 | 保留（按需读取） | 面试/知识库交付物，不是常驻系统指令 |
| `checks/verify_static.py` | 确定性检查 | 已编码 | 密钥扫描、workflow OIDC 检查、参数文件无 GUID、Python 编译 |
| `labctl` 的 verify 命令 | 运行时检查 | 已编码 | 工作区容量绑定、行数/隔离、语义模型结构、TEST 绑定泄漏和文件存在性 |
| `fabric/autolab/notebooks/*.ipynb` | 可执行代码 | 已编码 | 幂等、watermark、隔离与门禁逻辑本身是代码测试对象 |

原则：后续如果 agent 再次出现可避免的错误，优先在 `checks/`、`labctl` 验证或错误信息中加确定性约束，而不是在 prose 里追加一段提醒。
