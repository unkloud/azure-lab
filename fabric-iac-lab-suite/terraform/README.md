# Terraform 入门（starter）

用这个文件夹练习 provider 和 plan 审查纪律。当前的 Azure/Fabric trial capacity 是在 Terraform 之外创建的；微软的 Fabric provider 文档说明 trial capacity 不受支持。免费的 item 实验使用 trial workspace ID。默认文件只配置 Microsoft Fabric provider，并指向已创建的 Lakehouse。`paid-capacity.tf.example` 会被 Terraform 忽略；只在 Lab 2 才加入 AzureRM provider 并把该文件复制为激活的 `.tf` 文件名，且在了解清楚成本前保持 plan-only。

## 本地认证

本地学习时，安装 Terraform provider 和 Azure CLI，然后以你的开发者身份登录：

```sh
az login --allow-no-subscriptions
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
```

Fabric provider 配置为使用 Azure CLI 认证。CI 场景使用专门的 Entra service principal/workload identity，并且只授予所部署 item 所需的 workspace 角色。Service principal 的支持程度因资源而异；选择自动化身份前先查看每个 provider 资源的文档。绝不要把凭据放进 `.tfvars` 或 Git。

## 导入现有 Lakehouse（可选）

资源和 workspace ID 示例已经在这个文件夹里。在此目录下导入现有 item：

```sh
terraform init
terraform import fabric_lakehouse.hands_on \
  '<workspace-id>/<lakehouse-id>'
terraform plan
```

任何 apply 之前先审查 plan。Import 只跟踪 item 资源本身；不会把样例数据或每次表/文件操作变成 Terraform 管理的状态。修改 item 定义和数据工作流请用 Fabric Git/CLI/`fabric-cicd`。

## 付费 capacity 护栏

Azure 资源示例属于单独的付费 capacity 练习。启用之前：

1. 用 Azure 定价计算器估算目标 SKU/区域的价格。
2. 创建 subscription/resource group 级别的 budget 并配置告警接收人。
3. 保持显式 opt-in（`enable_paid_capacity`）默认为 false。
4. 审查完整的 Terraform plan，关注创建、替换、删除和角色变更。
5. 首次 apply 之前确认暂停/恢复和 workspace 重新绑定的方案。

Budget 是通知机制，不是硬性花费上限。只要 capacity 处于激活状态就可能产生费用，即使你没有交互式地使用 Fabric。学习实验不需要 apply 付费的 F-SKU capacity。