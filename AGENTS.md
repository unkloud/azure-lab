# AutoLab Agent Rules (minimal prose)

入口：`docs/autonomy-contract.md`，驱动：`./labctl`，证据：`artifacts/<stage>/summary.json`。

仅保留无法机械化的判断：
- 不创建/使用付费容量；不触碰 `My workspace`、`FabricLearnerLab` 现有内容。
- 仓库零密钥；CI 只用 OIDC。任何凭证只通过环境/Azure CLI 提供，不写入文件。
- 完成声明必须有可执行的 `labctl verify` PASS 与真实输出；build log 不算证明。
- 遇到新故障：先把它变成确定性检查或更明确的错误信息，再改代码/文档。
- 默认可逆、最小权限、零成本决策写入 `notes/decision-log.md`，不要停下来追问。
- 只在契约列出的停止条件（trial 过期、需付费资源、超范围不可逆、单单元 3 轮修复仍失败）停止。
